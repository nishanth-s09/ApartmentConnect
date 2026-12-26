import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Eye, EyeOff } from "lucide-react";
import { apiRequest, ApiError } from "../../api/client";
import type { UserDTO } from "../../api/types";
import { useAuth } from "../../hooks/useAuth";
import { BrandMark } from "../../components/ui/BrandMark";
import { Button, InputField } from "../../components/ui";
import { ArchitecturalCampusSvg } from "../../components/feedback/ArchitecturalCampusSvg";

function AuthShell({ title, subtitle, children }: { title: string; subtitle: string; children: React.ReactNode }) {
  return (
    <div className="min-h-screen grid md:grid-cols-12 bg-warm-ivory">
      {/* Still architectural visual left (desktop/tablet only; hidden on small phones) */}
      <div className="hidden md:flex md:col-span-6 lg:col-span-7 flex-col justify-between p-10 bg-[#EBF0EE] border-r border-soft-grey">
        <Link to="/" aria-label="Return home">
          <BrandMark />
        </Link>
        <div className="my-8 max-w-2xl mx-auto w-full rounded-card overflow-hidden border border-soft-grey shadow-soft bg-warm-ivory">
          <ArchitecturalCampusSvg className="w-full h-auto" />
        </div>
        <p className="text-sm text-muted max-w-md">
          Calm, role-protected apartment management. One portal — Management, Residents, and Security redirected securely by the server.
        </p>
      </div>
      {/* Plain form right */}
      <div className="md:col-span-6 lg:col-span-5 flex flex-col justify-center px-6 py-10 sm:px-10">
        <div className="w-full max-w-md mx-auto space-y-6">
          <div className="md:hidden">
            <Link to="/"><BrandMark /></Link>
          </div>
          <div className="space-y-1.5">
            <h1 className="font-display font-bold text-2xl text-deep-teal">{title}</h1>
            <p className="text-sm text-muted">{subtitle}</p>
          </div>
          {children}
        </div>
      </div>
    </div>
  );
}

export function LoginPage() {
  const navigate = useNavigate();
  const { setAuthenticated } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPw, setShowPw] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const data = await apiRequest<{ user: UserDTO; csrf_token: string; redirect_path: string }>(
        "/api/v1/auth/login",
        { method: "POST", json: { email, password } }
      );
      setAuthenticated(data.user, data.csrf_token, data.redirect_path);
      navigate(data.redirect_path, { replace: true });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Sign-in failed. Please try again.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AuthShell
      title="Sign in to ApartmentConnect"
      subtitle="Enter your email and password. You will be redirected to your role dashboard automatically."
    >
      <form onSubmit={onSubmit} className="space-y-4">
        <InputField
          label="Email address"
          name="email"
          type="email"
          autoComplete="email"
          required
          value={email}
          onChange={(e) => setEmail(e.target.value)}
        />
        <div className="relative">
          <InputField
            label="Password"
            name="password"
            type={showPw ? "text" : "password"}
            autoComplete="current-password"
            required
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            className="pr-11"
          />
          <button
            type="button"
            onClick={() => setShowPw((s) => !s)}
            aria-label={showPw ? "Hide password" : "Show password"}
            className="absolute right-3 top-[38px] p-1 text-muted hover:text-deep-teal"
          >
            {showPw ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
          </button>
        </div>
        {error && (
          <p role="alert" className="p-3 rounded-control bg-status-danger-bg text-status-danger-fg text-sm font-medium">
            {error}
          </p>
        )}
        <Button type="submit" className="w-full" loading={submitting}>
          Sign in
        </Button>
      </form>
      <div className="flex items-center justify-between text-sm pt-2">
        <Link to="/forgot-password" className="text-deep-teal font-medium hover:underline">
          Forgot password?
        </Link>
        <Link to="/register" className="text-muted hover:text-deep-teal">
          New resident? Register
        </Link>
      </div>
    </AuthShell>
  );
}

export function RegisterPage() {
  const [form, setForm] = useState({
    full_name: "",
    email: "",
    phone: "",
    password: "",
    registration_note: "",
  });
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [doneMessage, setDoneMessage] = useState<string | null>(null);

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const res = await apiRequest<{ message: string }>("/api/v1/auth/register", {
        method: "POST",
        json: form,
      });
      setDoneMessage(res.message);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not submit registration.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AuthShell
      title="Resident Registration"
      subtitle="New resident accounts stay pending until Management approves and links your flat."
    >
      {doneMessage ? (
        <div className="card-surface p-6 space-y-4">
          <p className="text-status-success-fg font-medium">{doneMessage}</p>
          <p className="text-sm text-muted">
            Once approved, sign in using your email and password.
          </p>
          <Link to="/login"><Button className="w-full">Back to Login</Button></Link>
        </div>
      ) : (
        <form onSubmit={onSubmit} className="space-y-4">
          <InputField
            label="Full name"
            required
            value={form.full_name}
            onChange={(e) => setForm({ ...form, full_name: e.target.value })}
          />
          <InputField
            label="Email address"
            type="email"
            required
            value={form.email}
            onChange={(e) => setForm({ ...form, email: e.target.value })}
          />
          <InputField
            label="Phone number"
            type="tel"
            inputMode="tel"
            value={form.phone}
            onChange={(e) => setForm({ ...form, phone: e.target.value })}
          />
          <InputField
            label="Password"
            type="password"
            required
            hint="Minimum 10 characters with letters and numbers or symbols."
            value={form.password}
            onChange={(e) => setForm({ ...form, password: e.target.value })}
          />
          <InputField
            label="Flat number / note (optional)"
            placeholder="e.g. Moving into Block A-201 as tenant"
            value={form.registration_note}
            onChange={(e) => setForm({ ...form, registration_note: e.target.value })}
          />
          {error && (
            <p role="alert" className="p-3 rounded-control bg-status-danger-bg text-status-danger-fg text-sm font-medium">
              {error}
            </p>
          )}
          <Button type="submit" className="w-full" loading={submitting}>
            Submit Registration
          </Button>
          <p className="text-sm text-center text-muted">
            Already approved? <Link to="/login" className="text-deep-teal font-medium hover:underline">Sign in</Link>
          </p>
        </form>
      )}
    </AuthShell>
  );
}

export function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const res = await apiRequest<{ message: string }>("/api/v1/auth/password-reset/request", {
        method: "POST",
        json: { email },
      });
      setMessage(res.message);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Request failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AuthShell
      title="Reset your password"
      subtitle="We will send a single-use expiring reset link (captured in the local server console during development)."
    >
      {message ? (
        <div className="card-surface p-6 space-y-4">
          <p className="text-sm text-charcoal">{message}</p>
          <Link to="/login"><Button variant="secondary" className="w-full">Back to Login</Button></Link>
        </div>
      ) : (
        <form onSubmit={onSubmit} className="space-y-4">
          <InputField label="Email address" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
          {error && <p role="alert" className="text-sm text-status-danger-fg">{error}</p>}
          <Button type="submit" className="w-full" loading={submitting}>Send reset link</Button>
          <p className="text-sm text-center">
            <Link to="/login" className="text-deep-teal hover:underline">Return to Sign in</Link>
          </p>
        </form>
      )}
    </AuthShell>
  );
}

export function ResetPasswordPage() {
  const params = new URLSearchParams(window.location.search);
  const token = params.get("token") || "";
  const [newPassword, setNewPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const res = await apiRequest<{ message: string }>("/api/v1/auth/password-reset/confirm", {
        method: "POST",
        json: { token, new_password: newPassword },
      });
      setMessage(res.message);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not reset password.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AuthShell title="Choose a new password" subtitle="Password reset tokens are single-use and expire after 30 minutes.">
      {message ? (
        <div className="card-surface p-6 space-y-4">
          <p className="text-status-success-fg font-medium">{message}</p>
          <Link to="/login"><Button className="w-full">Sign in now</Button></Link>
        </div>
      ) : (
        <form onSubmit={onSubmit} className="space-y-4">
          <InputField
            label="New password"
            type="password"
            required
            hint="Minimum 10 characters with letters and numbers or symbols."
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
          />
          {error && <p role="alert" className="text-sm text-status-danger-fg">{error}</p>}
          <Button type="submit" className="w-full" loading={submitting} disabled={!token}>
            Update password
          </Button>
          {!token && <p className="text-sm text-status-danger-fg">Missing reset token in URL.</p>}
        </form>
      )}
    </AuthShell>
  );
}
