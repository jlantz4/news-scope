"use client";

import { ReactNode } from "react";
import { ThemeProvider, useTheme } from "@/context/ThemeContext";
import Sidebar from "./Sidebar";
import TopNav from "./TopNav";
import Footer from "./Footer";
import ThemeToggle from "./ThemeToggle";

function LayoutContent({ children }: { children: ReactNode }) {
  const { theme } = useTheme();

  if (theme === "dark") {
    return (
      <>
        <Sidebar />
        <ThemeToggle />
        <main className="ml-16 min-h-screen p-6 transition-all duration-300">
          {children}
        </main>
      </>
    );
  }

  return (
    <>
      <TopNav />
      <ThemeToggle />
      <main className="mx-auto min-h-screen w-full max-w-7xl flex-1 px-4 py-6 sm:px-6 lg:px-8">
        {children}
      </main>
      <Footer />
    </>
  );
}

export default function LayoutWrapper({ children }: { children: ReactNode }) {
  return (
    <ThemeProvider>
      <LayoutContent>{children}</LayoutContent>
    </ThemeProvider>
  );
}
