"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useAuthStore } from "@/stores/auth";
import { cn } from "@/lib/utils";
import {
  LayoutDashboard,
  FileText,
  AlertTriangle,
  Search,
  CheckCircle,
  GitCompare,
  ClipboardList,
  Mic,
  BarChart3,
  Settings,
  LogOut,
} from "lucide-react";

const navItems = [
  { href: "/", label: "Dashboard", icon: LayoutDashboard, roles: ["CDSCO_OFFICER", "ADMIN"] },
  { href: "/documents", label: "Documents", icon: FileText, roles: ["CDSCO_OFFICER", "SPONSOR", "ADMIN"] },
  { href: "/sae", label: "SAE Reports", icon: AlertTriangle, roles: ["CDSCO_OFFICER", "INVESTIGATOR", "ADMIN"] },
  { href: "/query", label: "AI Query", icon: Search, roles: ["CDSCO_OFFICER", "SPONSOR", "INVESTIGATOR", "ADMIN"] },
  { href: "/completeness", label: "Completeness", icon: CheckCircle, roles: ["CDSCO_OFFICER", "ADMIN"] },
  { href: "/diff", label: "Version Diff", icon: GitCompare, roles: ["CDSCO_OFFICER", "ADMIN"] },
  { href: "/inspection", label: "Inspection", icon: ClipboardList, roles: ["CDSCO_OFFICER", "ADMIN"] },
  { href: "/evaluation", label: "Evaluation", icon: BarChart3, roles: ["CDSCO_OFFICER", "ADMIN"] },
  { href: "/settings", label: "Settings", icon: Settings, roles: ["ADMIN"] },
];

export function Sidebar() {
  const pathname = usePathname();
  const { role, clearAuth, fullName } = useAuthStore();

  const filteredNav = navItems.filter((item) => role && item.roles.includes(role));

  return (
    <aside className="flex h-screen w-64 flex-col border-r bg-card">
      <div className="flex h-16 items-center border-b px-6">
        <h1 className="text-lg font-bold text-primary">CDSCO RegIntel</h1>
      </div>

      <nav className="flex-1 space-y-1 px-3 py-4">
        {filteredNav.map((item) => (
          <Link
            key={item.href}
            href={item.href}
            className={cn(
              "flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors",
              pathname === item.href
                ? "bg-primary/10 text-primary"
                : "text-muted-foreground hover:bg-accent hover:text-accent-foreground"
            )}
          >
            <item.icon className="h-4 w-4" />
            {item.label}
          </Link>
        ))}
      </nav>

      <div className="border-t p-4">
        <div className="mb-2 text-sm font-medium">{fullName}</div>
        <div className="mb-3 text-xs text-muted-foreground">{role}</div>
        <button
          onClick={() => {
            clearAuth();
            window.location.href = "/login";
          }}
          className="flex w-full items-center gap-2 rounded-md px-3 py-2 text-sm text-muted-foreground hover:bg-accent hover:text-accent-foreground"
        >
          <LogOut className="h-4 w-4" />
          Sign Out
        </button>
      </div>
    </aside>
  );
}
