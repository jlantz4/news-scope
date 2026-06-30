"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Home,
  LayoutDashboard,
  Newspaper,
  Search,
  FileText,
  MessageSquare,
  BarChart3,
  Settings,
} from "lucide-react";

const navItems = [
  { href: "/", icon: Home, label: "Home" },
  { href: "/scrape", icon: LayoutDashboard, label: "Scrape" },
  { href: "/articles", icon: Newspaper, label: "Articles" },
  { href: "/analyze", icon: Search, label: "Analyze" },
  { href: "/results", icon: FileText, label: "Results" },
  { href: "/custom-analyze", icon: MessageSquare, label: "Custom" },
  { href: "/analytics", icon: BarChart3, label: "Analytics" },
  { href: "/settings", icon: Settings, label: "Settings" },
];

export default function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="group fixed left-0 top-0 z-40 flex h-screen w-16 flex-col border-r transition-all duration-300 hover:w-60"
      style={{
        backgroundColor: "var(--bg-secondary)",
        borderColor: "var(--border)",
      }}
    >
      {/* Logo */}
      <div className="flex h-16 items-center justify-center px-4">
        <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-[#7c3aed] text-white font-bold text-xl">
          N
        </div>
        <span className="ml-3 overflow-hidden whitespace-nowrap text-lg font-semibold opacity-0 transition-opacity duration-300 group-hover:opacity-100"
          style={{ color: "var(--text-primary)" }}
        >
          NewsScope
        </span>
      </div>

      {/* Navigation */}
      <nav className="mt-4 flex flex-1 flex-col gap-1 px-2">
        {navItems.map(({ href, icon: Icon, label }) => {
          const isActive = pathname === href;
          return (
            <Link
              key={href}
              href={href}
              className="relative flex items-center rounded-lg px-3 py-2.5 transition-colors duration-200"
              style={{
                backgroundColor: isActive ? "rgba(124, 58, 237, 0.15)" : "transparent",
                color: isActive ? "#7c3aed" : "var(--text-secondary)",
              }}
              onMouseEnter={(e) => {
                if (!isActive) {
                  e.currentTarget.style.backgroundColor = "rgba(124, 58, 237, 0.08)";
                }
              }}
              onMouseLeave={(e) => {
                if (!isActive) {
                  e.currentTarget.style.backgroundColor = "transparent";
                }
              }}
            >
              {isActive && (
                <div className="absolute left-0 top-1/2 h-6 w-1 -translate-y-1/2 rounded-r-full bg-[#7c3aed]" />
              )}
              <Icon className="h-5 w-5 shrink-0" />
              <span className="ml-3 overflow-hidden whitespace-nowrap text-sm font-medium opacity-0 transition-opacity duration-300 group-hover:opacity-100">
                {label}
              </span>
            </Link>
          );
        })}
      </nav>
    </aside>
  );
}
