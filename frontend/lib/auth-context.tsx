"use client";
import { createContext, useContext, useEffect, useState, useCallback, ReactNode } from "react";
import { getAccessToken, setAccessToken, API_BASE } from "./supabase";

interface AuthState {
  userId: string | null;
  userCode: string | null;
  displayName: string | null;
  loading: boolean;
  accessToken: string | null;
  getCurrentToken: () => Promise<string | null>;
  signInWithEmail: (email: string, password: string) => Promise<string | null>;
  register: (userCode: string, password: string, displayName?: string) => Promise<string | null>;
  signOut: () => Promise<void>;
}

const AuthContext = createContext<AuthState | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [userId, setUserId] = useState<string | null>(null);
  const [userCode, setUserCode] = useState<string | null>(null);
  const [displayName, setDisplayName] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [accessToken, setAccessTokenState] = useState<string | null>(null);

  useEffect(() => {
    getAccessToken().then((token) => {
      if (token) {
        setAccessTokenState(token);
        try {
          const payload = JSON.parse(atob(token.split(".")[1]));
          setUserCode(payload.user_code || null);
        } catch {
          setAccessToken(null);
          setAccessTokenState(null);
        }
      }
      setLoading(false);
    });
  }, []);

  const signInWithEmail = async (email: string, password: string): Promise<string | null> => {
    try {
      const res = await fetch(`${API_BASE}/api/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
      });
      if (!res.ok) {
        const err = await res.json();
        return err.detail || "Login failed";
      }
      const data = await res.json();
      await setAccessToken(data.access_token);
      setAccessTokenState(data.access_token);
      setUserId(data.user_id);
      setUserCode(data.user_code);
      setDisplayName(data.display_name || null);
      return null;
    } catch (err: any) {
      return err.message || "Connection failed";
    }
  };

  const register = async (userCode: string, password: string, displayName?: string): Promise<string | null> => {
    try {
      const res = await fetch(`${API_BASE}/api/auth/register`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ user_code: userCode, password, display_name: displayName || null }),
      });
      if (!res.ok) {
        const err = await res.json();
        return err.detail || "Registration failed";
      }
      const data = await res.json();
      await setAccessToken(data.access_token);
      setAccessTokenState(data.access_token);
      setUserId(data.user_id);
      setUserCode(data.user_code);
      setDisplayName(data.display_name || null);
      return null;
    } catch (err: any) {
      return err.message || "Connection failed";
    }
  };

  const signOut = async () => {
    await setAccessToken(null);
    setAccessTokenState(null);
    setUserId(null);
    setUserCode(null);
    setDisplayName(null);
  };

  return (
    <AuthContext.Provider
      value={{
        userId,
        userCode,
        displayName,
        loading,
        accessToken,
        getCurrentToken: getAccessToken,
        signInWithEmail,
        register,
        signOut,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthState {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
