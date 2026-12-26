import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { apiRequest, ApiError, setCsrfToken } from "../api/client";
import type { UserDTO } from "../api/types";

interface MeResponse {
  user: UserDTO;
  csrf_token: string;
  redirect_path: string;
  enabled_phase: string;
  app_timezone: string;
  razorpay_mode: string;
}

interface AuthContextValue {
  user: UserDTO | null;
  loading: boolean;
  redirectPath: string | null;
  refreshAuth: () => Promise<UserDTO | null>;
  setAuthenticated: (user: UserDTO, csrfToken: string, redirectPath: string) => void;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<UserDTO | null>(null);
  const [redirectPath, setRedirectPath] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const queryClient = useQueryClient();

  const refreshAuth = async (): Promise<UserDTO | null> => {
    try {
      const data = await apiRequest<MeResponse>("/api/v1/auth/me");
      setUser(data.user);
      setRedirectPath(data.redirect_path);
      setCsrfToken(data.csrf_token);
      return data.user;
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        setUser(null);
        setRedirectPath(null);
        setCsrfToken(null);
      }
      return null;
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void refreshAuth();
  }, []);

  const setAuthenticated = (nextUser: UserDTO, csrfToken: string, nextRedirect: string) => {
    setUser(nextUser);
    setCsrfToken(csrfToken);
    setRedirectPath(nextRedirect);
    setLoading(false);
    queryClient.clear();
  };

  const logout = async () => {
    try {
      await apiRequest("/api/v1/auth/logout", { method: "POST" });
    } catch {
      // Clear client state even if session already expired server-side
    }
    setUser(null);
    setRedirectPath(null);
    setCsrfToken(null);
    queryClient.clear();
  };

  return (
    <AuthContext.Provider value={{ user, loading, redirectPath, refreshAuth, setAuthenticated, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
