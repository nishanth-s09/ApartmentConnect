# ApartmentConnect — Authentication & Session Security Design

> **Status:** Draft Blueprint (Step 0) — Awaiting Approval.  
> **Strategy:** Stateful server-side sessions in PostgreSQL with `HttpOnly`, `Secure`, `SameSite=Lax` cookies, synchronizer CSRF token, Argon2id hashing, and rate limiting. **No JWTs in `localStorage`.**

---

## 1. Account Lifecycle & Provisioning

```mermaid
stateDiagram-v2
    [*] --> Pending: Resident self-registers
    Pending --> Active: Management approves (+ optional flat link)
    Pending --> Rejected: Management rejects (reason stored)
    [*] --> Active: CLI creates first Management\nor Management creates Mgmt/Security
    Active --> Deactivated: Move-out / Management action (sessions revoked)
    Deactivated --> Active: Management reactivates
    Deactivated --> Archived: Long-term retention (history preserved)
```

1. **First Management Account:** Created exclusively via `flask create-management` CLI command (never a public signup route or hardcoded credential). Reads credentials interactively (`getpass`) or from environment variables.
2. **Additional Management & Security Accounts:** Created only by an authenticated Management user via `POST /api/v1/users`. Users can never set or modify their own `role`.
3. **Resident Self-Registration:** Public `POST /api/v1/auth/register` always forces `role = 'resident'` and `status = 'pending'`. Pending accounts cannot log into the Resident dashboard; attempting to log in shows a clear `"Your registration is awaiting Management approval"` message.
4. **Move-Out:** When Management sets `move_out_date` on a resident's only active residency, the account's active dashboard access is revoked (existing sessions invalidated immediately) while historical complaints, payments, and audit records remain intact.

---

## 2. Password Hashing & Policy

- **Algorithm:** **Argon2id** (`argon2-cffi`) using OWASP-recommended parameters (configurable in `.env` for fast unit testing vs strong production).
- **Minimum Policy:** ≥ 10 characters, checked against a small list of common weak passwords; exact rules displayed clearly on registration and reset forms.
- **Change / Reset:** Both flows revoke all active sessions for the user (on password change, optionally keeping the current session rotated with a fresh session ID).

---

## 3. Server-Side Sessions & Cookies

- **Cookie Name:** `ac_session` (prefixed `__Host-ac_session` in HTTPS production if desired — requires `Secure`, `Path=/`, no `Domain`).
- **Cookie Flags:**
  - `HttpOnly = True` (inaccessible to JavaScript)
  - `Secure = True` in production (`SESSION_COOKIE_SECURE=true`; configurable to `false` strictly on `http://localhost` dev)
  - `SameSite = "Lax"` (prevents cross-site POST cookie attachment while allowing top-level navigation)
- **Token Storage:** Raw cookie value is a 256-bit CSPRNG token (`secrets.token_urlsafe(32)`). PostgreSQL stores **only its SHA-256 hash** (`user_sessions.token_hash`).
- **Session Expiry:**
  - Proposed default: **12 hours** sliding/idle or **7 days** max absolute lifetime (`Security` kiosk sessions shorter: **8 hours** shift max). **[DECISION NEEDED]**
- **Revocation:** Logout, password reset, account deactivation, role change, and move-out immediately set `revoked_at = NOW()`.

---

## 4. CSRF Protection

Because authentication uses cookies, every state-changing request (`POST`, `PUT`, `PATCH`, `DELETE`) requires CSRF validation:
1. Session creation generates a per-session random CSRF token (stored hashed in `user_sessions.csrf_token_hash`, returned in JSON from `/api/v1/auth/me` and `/api/v1/auth/csrf`).
2. Pre-login forms (`login`, `register`, `password-reset/request`, `contact`) use a short-lived signed double-submit CSRF cookie issued by `GET /api/v1/auth/csrf`.
3. Frontend attaches `X-CSRF-Token` automatically via `src/api/client.ts`.
4. **Exception:** `POST /api/v1/webhooks/razorpay` bypasses session CSRF because it is server-to-server; it instead enforces strict **HMAC-SHA256 signature verification** against raw request bytes.

---

## 5. Single Login Flow & Role Redirect

```mermaid
sequenceDiagram
    participant U as User (Browser)
    participant API as Flask /api/v1/auth/login
    participant DB as PostgreSQL
    participant Mail as EmailProvider

    U->>API: POST email + password + CSRF header
    API->>API: Check IP + email rate limit
    API->>DB: Lookup user by lower(email)
    API->>API: Verify Argon2id hash (constant-time dummy check if missing)
    alt Invalid or pending/deactivated
        API->>DB: Insert login_history (success=false, reason)
        API->>API: Evaluate suspicious pattern (burst failures)
        API-->>U: 401 Generic invalid credentials / 403 Pending approval
    else Valid & active
        API->>DB: Insert user_sessions (hashed token + CSRF)
        API->>DB: Insert login_history (success=true, check new IP/UA)
        opt Suspicious login detected
            API->>DB: Create Management/user notification
            API->>Mail: Send suspicious-login alert (console in dev)
        end
        API-->>U: 200 OK + Set-Cookie + { user, redirect_path }
        U->>U: Navigate to /management | /resident | /security
    end
```

---

## 6. Password Reset (Expiring Single-Use Tokens)

1. `POST /api/v1/auth/password-reset/request` **always** returns `200 OK` with a generic message so attackers cannot enumerate registered emails.
2. If the email exists and is active: generate 256-bit CSPRNG token, store SHA-256 hash in `password_reset_tokens` with `expires_at = NOW() + 30 minutes`, invalidate any previous unused tokens for that user, send link via `EmailProvider`.
3. `POST /api/v1/auth/password-reset/confirm` verifies token hash exists, `used_at IS NULL`, and `expires_at > NOW()` inside a DB transaction; updates `password_hash`; marks `used_at = NOW()`; revokes **all** active sessions.

---

## 7. Rate Limiting & Suspicious-Login Alerts

- **Login:** `5` failed attempts per `(email, IP)` per `15 min` → temporary lockout (`429 Too Many Requests` with `Retry-After`).
- **Register:** `5` requests per IP per `hour`.
- **Password Reset Request:** `3` requests per email per `hour`; `10` per IP per `hour`.
- **Parcel OTP Verification:** `5` attempts per parcel per `15 min` (locks code after repeated failures, notifies Management).
- **Suspicious-Login Triggers:**
  - Login from a previously unseen IP/user-agent for a Management account.
  - `≥ 3` failed logins followed by a successful login within 15 minutes.
  - Triggers `login_history.is_suspicious = true`, an in-app alert, and an email via `EmailProvider`.
- **Email Capture in Dev:** `ConsoleEmailProvider` logs reset links and alerts to local terminal stdout only (never returned in HTTP JSON).

> **Note:** All secrets (`SECRET_KEY`, `DEMO_*_PASSWORD`, `EMAIL_*`) live exclusively in `.env` and are documented as blank placeholders in `.env.example`.

---

## 8. Security Headers (Applied to All Responses)

- `Content-Security-Policy` (restrict scripts/styles/connect to same-origin + Google Fonts if not self-hosted + Razorpay checkout script strictly when configured; WebGL blob/worker safe for R3F)
- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: DENY`
- `Referrer-Policy: strict-origin-when-cross-origin`
- `Permissions-Policy: camera=(), microphone=(), geolocation=()`
- `Strict-Transport-Security` (enabled in HTTPS production only)
