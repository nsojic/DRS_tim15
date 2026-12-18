import { createContext, useContext, useEffect, useState } from "react";
import { apiFetch, getToken, removeToken, setToken } from "../services/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  // loading = true dok ne proverimo da li stari token iz localStorage još važi
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function restoreSession() {
      const token = getToken();
      if (!token) {
        setLoading(false);
        return;
      }

      try {
        const data = await apiFetch("/auth/me");
        setUser(data.user);
      } catch {
        // Ako je token istekao ili je na crnoj listi u Redis-u, čistimo ga lokalno
        removeToken();
        setUser(null);
      } finally {
        setLoading(false);
      }
    }

    restoreSession();
  }, []);

  async function login(email, password) {
    const data = await apiFetch("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
    setToken(data.access_token);
    setUser(data.user);
    return data.user;
  }

  async function register(payload) {
    const data = await apiFetch("/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    return data.user;
  }

  async function logout() {
    try {
      // Obaveštava backend da stavi JWT token na crnu listu u Redis-u
      await apiFetch("/auth/logout", { method: "POST" });
    } catch {
      // Čak i ako je token već istekao ili server nedostupan, lokalno se odjavljujemo
    } finally {
      removeToken();
      setUser(null);
    }
  }

  async function refreshUser() {
    const data = await apiFetch("/auth/me");
    setUser(data.user);
    return data.user;
  }

  return (
    <AuthContext.Provider
      value={{ user, setUser, loading, login, register, logout, refreshUser }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth mora da se koristi unutar AuthProvider-a.");
  }
  return ctx;
}