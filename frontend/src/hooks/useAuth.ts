"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { useAuthStore } from "@/stores/auth";

export function useRequireAuth() {
  const { isAuthenticated, clearAuth } = useAuthStore();
  const router = useRouter();

  useEffect(() => {
    if (!isAuthenticated()) {
      router.push("/login");
    }
  }, [isAuthenticated, router]);

  return { isAuthenticated, logout: clearAuth };
}

export function useRequireRole(...roles: string[]) {
  const { role, ...rest } = useAuthStore();
  const router = useRouter();

  useEffect(() => {
    if (!rest.isAuthenticated()) {
      router.push("/login");
    } else if (role && !roles.includes(role)) {
      router.push("/");
    }
  }, [role, roles, rest, router]);

  return { ...rest, role };
}
