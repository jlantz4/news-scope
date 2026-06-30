"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useState } from "react";
import { ChevronDown, Menu, X } from "lucide-react";

const mainLinks = [
  { href: "/", label: "Home" },
  { href: "/articles", label: "Articles" },
  { href: "/analyze", label: "Analyze" },
  { href: "/analytics", label: "Analytics" },
];

const moreLinks = [
  { href: "/scrape", label: "Scrape" },
  { href: "/results", label: "Results" },
  { href: "/custom", label: "Custom Analysis" },
  { href: "/settings", label: "Settings" },
];

export default function TopNav() {
  const pathname = usePathname();
  const router = useRouter();
  const [moreOpen, setMoreOpen] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <header
      className="sticky top-0 z-40 border-b"
      style={{
        backgroundColor: "var(--bg-card)",
        borderColor: "var(--border)",
        boxShadow: "0 1px 3px rgba(0,0,0,0.05)",
      }}
    >
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
        {/* Logo */}
        <Link href="/" className="flex items-center gap-2">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-[#2563eb] text-white font-bold text-sm">
            V
          </div>
          <span className="text-lg font-semibold" style={{ color: "var(--text-primary)" }}>
            NewsScope
          </span>
        </Link>

        {/* Desktop Navigation */}
        <nav className="hidden items-center gap-1 md:flex">
          {mainLinks.map(({ href, label }) => {
            const isActive = pathname === href;
            return (
              <Link
                key={href}
                href={href}
                className="rounded-lg px-3 py-2 text-sm font-medium transition-colors duration-200"
                style={{
                  color: isActive ? "#2563eb" : "var(--text-secondary)",
                  backgroundColor: isActive ? "rgba(37, 99, 235, 0.08)" : "transparent",
                }}
                onMouseEnter={(e) => {
                  if (!isActive) e.currentTarget.style.color = "#2563eb";
                }}
                onMouseLeave={(e) => {
                  if (!isActive) e.currentTarget.style.color = "var(--text-secondary)";
                }}
              >
                {label}
              </Link>
            );
          })}

          {/* More Dropdown */}
          <div className="relative">
            <button
              onClick={() => setMoreOpen(!moreOpen)}
              className="flex items-center gap-1 rounded-lg px-3 py-2 text-sm font-medium transition-colors duration-200"
              style={{ color: "var(--text-secondary)" }}
              onMouseEnter={(e) => { e.currentTarget.style.color = "#2563eb"; }}
              onMouseLeave={(e) => { e.currentTarget.style.color = "var(--text-secondary)"; }}
            >
              More
              <ChevronDown className="h-4 w-4" />
            </button>
            {moreOpen && (
              <>
                <div className="fixed inset-0" onClick={() => setMoreOpen(false)} />
                <div
                  className="absolute right-0 top-full mt-1 w-48 rounded-lg border py-1 shadow-lg"
                  style={{
                    backgroundColor: "var(--bg-card)",
                    borderColor: "var(--border)",
                  }}
                >
                  {moreLinks.map(({ href, label }) => (
                    <Link
                      key={href}
                      href={href}
                      onClick={() => setMoreOpen(false)}
                      className="block px-4 py-2 text-sm transition-colors duration-200"
                      style={{ color: "var(--text-secondary)" }}
                      onMouseEnter={(e) => {
                        e.currentTarget.style.backgroundColor = "rgba(37, 99, 235, 0.08)";
                        e.currentTarget.style.color = "#2563eb";
                      }}
                      onMouseLeave={(e) => {
                        e.currentTarget.style.backgroundColor = "transparent";
                        e.currentTarget.style.color = "var(--text-secondary)";
                      }}
                    >
                      {label}
                    </Link>
                  ))}
                </div>
              </>
            )}
          </div>
        </nav>

        {/* Right side */}
        <div className="flex items-center gap-3">
          <button
            onClick={() => router.push("/scrape")}
            className="hidden rounded-lg bg-[#2563eb] px-4 py-2 text-sm font-medium text-white transition-colors duration-200 hover:bg-[#1d4ed8] md:block"
          >
            Get Started
          </button>

          {/* Mobile menu button */}
          <button
            onClick={() => setMobileOpen(!mobileOpen)}
            className="rounded-lg p-2 md:hidden"
            style={{ color: "var(--text-primary)" }}
          >
            {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>
      </div>

      {/* Mobile Navigation */}
      {mobileOpen && (
        <nav
          className="border-t px-4 py-2 md:hidden"
          style={{ borderColor: "var(--border)" }}
        >
          {[...mainLinks, ...moreLinks].map(({ href, label }) => (
            <Link
              key={href}
              href={href}
              onClick={() => setMobileOpen(false)}
              className="block rounded-lg px-3 py-2 text-sm font-medium"
              style={{
                color: pathname === href ? "#2563eb" : "var(--text-secondary)",
              }}
            >
              {label}
            </Link>
          ))}
          <button
            onClick={() => { router.push("/scrape"); setMobileOpen(false); }}
            className="mt-2 w-full rounded-lg bg-[#2563eb] px-4 py-2 text-sm font-medium text-white"
          >
            Get Started
          </button>
        </nav>
      )}
    </header>
  );
}
