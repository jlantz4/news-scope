"use client";

import { useState, useEffect } from "react";
import { useTheme } from "@/context/ThemeContext";
import { api } from "@/lib/api";
import { Sun, Moon } from "lucide-react";

export default function SettingsPage() {
  const { theme, toggleTheme } = useTheme();
  const [settings, setSettings] = useState<any>(null);

  useEffect(() => {
    api.getSettings().then(setSettings).catch(() => {});
  }, []);

  return (
    <div className="space-y-6 max-w-2xl">
      <h1 className="text-2xl font-bold">Settings</h1>

      {/* Theme */}
      <div className="bg-[var(--bg-card)] rounded-xl border border-[var(--border)] p-6">
        <h2 className="font-semibold mb-4">Appearance</h2>
        <div className="flex items-center justify-between">
          <span className="text-sm">Theme</span>
          <button onClick={toggleTheme} className="flex items-center gap-2 px-4 py-2 rounded-lg bg-[var(--bg-secondary)] border border-[var(--border)]">
            {theme === "dark" ? <Moon size={16} /> : <Sun size={16} />}
            <span className="text-sm capitalize">{theme}</span>
          </button>
        </div>
      </div>

      {/* API Status */}
      {settings && (
        <div className="bg-[var(--bg-card)] rounded-xl border border-[var(--border)] p-6">
          <h2 className="font-semibold mb-4">API Configuration</h2>
          <div className="space-y-3">
            {[
              { label: "OpenAI", configured: settings.has_openai_key },
              { label: "Anthropic", configured: settings.has_anthropic_key },
              { label: "xAI", configured: settings.has_xai_key },
              { label: "NewsAPI", configured: settings.has_newsapi_key },
              { label: "Mediastack", configured: settings.has_mediastack_key },
            ].map((item) => (
              <div key={item.label} className="flex items-center justify-between py-2 border-b border-[var(--border)] last:border-0">
                <span className="text-sm">{item.label}</span>
                <span className={`text-xs px-2 py-1 rounded ${item.configured ? "bg-green-500/20 text-green-500" : "bg-red-500/20 text-red-500"}`}>
                  {item.configured ? "Configured" : "Not Set"}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Scheduler */}
      {settings && (
        <div className="bg-[var(--bg-card)] rounded-xl border border-[var(--border)] p-6">
          <h2 className="font-semibold mb-4">Scheduler Intervals</h2>
          <div className="space-y-3 text-sm">
            <div className="flex justify-between">
              <span>BS4 Scrape Interval</span>
              <span className="text-[var(--text-secondary)]">{settings.scrape_interval_hours}h</span>
            </div>
            <div className="flex justify-between">
              <span>NewsAPI Pull Interval</span>
              <span className="text-[var(--text-secondary)]">{settings.newsapi_interval_hours}h</span>
            </div>
            <div className="flex justify-between">
              <span>Mediastack Pull Interval</span>
              <span className="text-[var(--text-secondary)]">{settings.mediastack_interval_hours}h</span>
            </div>
          </div>
        </div>
      )}

      <p className="text-xs text-[var(--text-secondary)]">
        API keys and scheduler intervals are configured via environment variables in .env
      </p>
    </div>
  );
}
