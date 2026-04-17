import { create } from "zustand";
import { persist } from "zustand/middleware";

interface AuthState {
  accessToken: string | null;
  refreshToken: string | null;
  userId: string | null;
  role: string | null;
  fullName: string | null;
  setAuth: (data: {
    access_token: string;
    refresh_token: string;
    user_id: string;
    role: string;
    full_name: string;
  }) => void;
  clearAuth: () => void;
  isAuthenticated: () => boolean;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set, get) => ({
      accessToken: null,
      refreshToken: null,
      userId: null,
      role: null,
      fullName: null,
      setAuth: (data) => {
        if (typeof window !== "undefined") {
          localStorage.setItem("access_token", data.access_token);
          localStorage.setItem("refresh_token", data.refresh_token);
        }
        set({
          accessToken: data.access_token,
          refreshToken: data.refresh_token,
          userId: data.user_id,
          role: data.role,
          fullName: data.full_name,
        });
      },
      clearAuth: () => {
        if (typeof window !== "undefined") {
          localStorage.removeItem("access_token");
          localStorage.removeItem("refresh_token");
        }
        set({
          accessToken: null,
          refreshToken: null,
          userId: null,
          role: null,
          fullName: null,
        });
      },
      isAuthenticated: () => get().accessToken !== null,
    }),
    { name: "cdsco-auth" }
  )
);
