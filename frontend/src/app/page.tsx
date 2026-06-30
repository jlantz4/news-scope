"use client";

import { useTheme } from "@/context/ThemeContext";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import Link from "next/link";
import { BarChart3, Scale, Flag, ArrowRight, Download, Search } from "lucide-react";

function DarkDashboard() {
  const [articleCount, setArticleCount] = useState(0);
  const [analysisCount, setAnalysisCount] = useState(0);

  useEffect(() => {
    api.getArticleCount().then((d) => setArticleCount(d.total)).catch(() => {});
    api.getResultsCount().then((d) => setAnalysisCount(d.total)).catch(() => {});
  }, []);

  return (
    <div className="space-y-8">
      {/* Hero */}
      <div className="text-center py-12">
        <h1 className="text-4xl md:text-5xl font-bold leading-tight mb-4">
          Retrieve and analyze news articles in real-time with our advanced semantic search platform.
        </h1>
        <div className="flex items-center justify-center gap-4 mt-8 max-w-xl mx-auto">
          <div className="flex-1 relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-[var(--text-secondary)]" size={18} />
            <input
              type="text"
              placeholder="Search Articles"
              className="w-full pl-10 pr-4 py-2.5 rounded-lg bg-[var(--bg-secondary)] border border-[var(--border)] text-[var(--text-primary)] placeholder:text-[var(--text-secondary)]"
            />
          </div>
        </div>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-[var(--bg-card)] rounded-xl p-6 border border-[var(--border)]">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-lg font-bold">Top 5 Most Impactful Articles</h2>
              <p className="text-xs text-[var(--text-secondary)]">(Based on Engagement & Authority)</p>
            </div>
            <Link href="/analyze" className="px-4 py-1.5 rounded-lg bg-[var(--bg-secondary)] text-sm hover:bg-[var(--accent)] transition-colors">
              Analyze
            </Link>
          </div>
          <div className="space-y-3">
            {articleCount > 0 ? (
              <p className="text-sm text-[var(--text-secondary)]">{articleCount} articles in database. <Link href="/articles" className="text-[var(--accent)]">View all</Link></p>
            ) : (
              <p className="text-sm text-[var(--text-secondary)]">No articles yet. <Link href="/scrape" className="text-[var(--accent)]">Start scraping</Link></p>
            )}
          </div>
        </div>

        <div className="bg-[var(--bg-card)] rounded-xl p-6 border border-[var(--border)]">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-lg font-bold">Controversial Narratives</h2>
              <p className="text-xs text-[var(--text-secondary)]">Top 5 Misleading Headlines</p>
            </div>
            <Link href="/analytics" className="px-4 py-1.5 rounded-lg bg-[var(--bg-secondary)] text-sm hover:bg-[var(--accent)] transition-colors">
              Export Data
            </Link>
          </div>
          <div className="space-y-3">
            {analysisCount > 0 ? (
              <p className="text-sm text-[var(--text-secondary)]">{analysisCount} analyses completed. <Link href="/results" className="text-[var(--accent)]">View results</Link></p>
            ) : (
              <p className="text-sm text-[var(--text-secondary)]">No analyses yet. <Link href="/analyze" className="text-[var(--accent)]">Run analysis</Link></p>
            )}
          </div>
        </div>
      </div>

      {/* Quick Actions */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {[
          { label: "Scrape Articles", href: "/scrape", icon: Download },
          { label: "View Articles", href: "/articles", icon: Search },
          { label: "Run Analysis", href: "/analyze", icon: BarChart3 },
          { label: "Analytics", href: "/analytics", icon: Scale },
        ].map((item) => (
          <Link key={item.href} href={item.href} className="p-4 rounded-xl bg-[var(--bg-card)] border border-[var(--border)] hover:border-[var(--accent)] transition-all text-center">
            <item.icon className="mx-auto mb-2 text-[var(--accent)]" size={24} />
            <span className="text-sm font-medium">{item.label}</span>
          </Link>
        ))}
      </div>
    </div>
  );
}

function LightLanding() {
  return (
    <div className="space-y-16">
      <section className="text-center py-16 bg-gradient-to-br from-blue-50 to-white rounded-2xl">
        <h1 className="text-4xl md:text-5xl font-bold text-gray-900 mb-4">
          News Article Analysis Features
        </h1>
      </section>

      <section className="grid grid-cols-1 md:grid-cols-3 gap-8">
        {[
          { icon: BarChart3, title: "Sentiment Analysis", desc: "Our advanced sentiment analysis engine provides detailed emotional tone assessment of news coverage." },
          { icon: Scale, title: "Bias Detection", desc: "Comprehensive bias detection using multi-dimensional analysis across political spectrum and source balance." },
          { icon: Flag, title: "Clickbait Title Flagger", desc: "Identify misleading content with our AI-powered clickbait detection and title analysis system." },
        ].map((feature) => (
          <div key={feature.title} className="p-8 rounded-xl border border-gray-200 bg-white shadow-sm hover:shadow-md transition-shadow text-center">
            <feature.icon className="mx-auto mb-4 text-blue-600" size={48} strokeWidth={1.5} />
            <h3 className="text-xl font-bold mb-2 text-gray-900">{feature.title}</h3>
            <p className="text-gray-600 text-sm">{feature.desc}</p>
          </div>
        ))}
      </section>

      <section className="bg-gray-50 rounded-2xl p-12 text-center">
        <h2 className="text-3xl font-bold text-gray-900 mb-10">How It Works</h2>
        <div className="flex flex-col md:flex-row items-center justify-center gap-8">
          {[
            { icon: Download, label: "Upload Article" },
            { icon: BarChart3, label: "AI Analyzes Content" },
            { icon: Search, label: "Get Insights" },
          ].map((step, i) => (
            <div key={step.label} className="flex items-center gap-6">
              <div className="flex flex-col items-center">
                <div className="w-20 h-20 rounded-full bg-blue-100 flex items-center justify-center mb-3">
                  <step.icon className="text-blue-600" size={32} />
                </div>
                <span className="font-medium text-gray-900">{step.label}</span>
              </div>
              {i < 2 && <ArrowRight className="text-gray-400 hidden md:block" size={24} />}
            </div>
          ))}
        </div>
      </section>

      <section className="text-center pb-8">
        <Link href="/scrape" className="inline-flex items-center gap-2 px-8 py-3 bg-blue-600 text-white rounded-lg font-semibold hover:bg-blue-700 transition-colors">
          Get Started <ArrowRight size={18} />
        </Link>
      </section>
    </div>
  );
}

export default function HomePage() {
  const { theme } = useTheme();
  return theme === "dark" ? <DarkDashboard /> : <LightLanding />;
}
