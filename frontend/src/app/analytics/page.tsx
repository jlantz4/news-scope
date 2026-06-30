"use client";

import { useState, useEffect } from "react";
import { api } from "@/lib/api";
import AgencyChart from "@/components/charts/AgencyChart";
import BiasDistribution from "@/components/charts/BiasDistribution";
import FallacyRanking from "@/components/charts/FallacyRanking";
import CredibilityChart from "@/components/charts/CredibilityChart";
import Link from "next/link";

export default function AnalyticsPage() {
  const [report, setReport] = useState<any>(null);
  const [hasData, setHasData] = useState(false);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState("fallacies");

  useEffect(() => {
    api.getAnalyticsReport().then((d: any) => {
      setHasData(d.has_data);
      setReport(d.report);
    }).catch(() => {}).finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="text-center py-12">Loading...</div>;

  if (!hasData || !report) {
    return (
      <div className="text-center py-12 space-y-4">
        <h1 className="text-2xl font-bold">Analytics Dashboard</h1>
        <p className="text-[var(--text-secondary)]">No analysis data available yet.</p>
        <Link href="/analyze" className="inline-block px-6 py-2 bg-[var(--accent)] text-white rounded-lg">Run Analysis</Link>
      </div>
    );
  }

  const summary = report.summary || {};
  const agencyData = Object.entries(report.by_agency || {}).map(([agency, data]: [string, any]) => ({
    agency, ...data,
  }));

  return (
    <div className="space-y-8">
      <h1 className="text-2xl font-bold">Analytics Dashboard</h1>

      {/* Summary Stats */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {[
          { label: "Articles Analyzed", value: summary.total_analyzed || 0 },
          { label: "With Fallacies", value: `${summary.fallacy_rate_percent || 0}%`, warn: (summary.fallacy_rate_percent || 0) > 30 },
          { label: "Significant Bias", value: `${summary.significant_bias_rate_percent || 0}%`, warn: (summary.significant_bias_rate_percent || 0) > 30 },
          { label: "Avg Credibility", value: `${Math.round((summary.avg_credibility || 0) * 100)}%` },
        ].map((stat) => (
          <div key={stat.label} className="bg-[var(--bg-card)] rounded-xl border border-[var(--border)] p-4">
            <div className="text-xs text-[var(--text-secondary)] uppercase tracking-wide">{stat.label}</div>
            <div className={`text-2xl font-bold mt-1 ${stat.warn ? "text-yellow-500" : ""}`}>{stat.value}</div>
          </div>
        ))}
      </div>

      {/* Agency Comparison */}
      {agencyData.length > 0 && (
        <div className="bg-[var(--bg-card)] rounded-xl border border-[var(--border)] p-6">
          <h2 className="font-semibold mb-4">Agency Credibility Comparison</h2>
          <AgencyChart data={agencyData} />
        </div>
      )}

      {/* Bias Distribution */}
      {report.bias_distribution && (
        <div className="bg-[var(--bg-card)] rounded-xl border border-[var(--border)] p-6">
          <h2 className="font-semibold mb-4">Bias Distribution</h2>
          <BiasDistribution data={report.bias_distribution} />
        </div>
      )}

      {/* Fallacy Ranking */}
      {report.fallacy_analysis?.fallacy_ranking?.length > 0 && (
        <div className="bg-[var(--bg-card)] rounded-xl border border-[var(--border)] p-6">
          <h2 className="font-semibold mb-4">Most Common Fallacies</h2>
          <FallacyRanking data={report.fallacy_analysis.fallacy_ranking} />
        </div>
      )}

      {/* Worst Offenders */}
      {report.worst_offenders && (
        <div className="bg-[var(--bg-card)] rounded-xl border border-[var(--border)] p-6">
          <h2 className="font-semibold mb-4">Articles Requiring Attention</h2>
          <div className="flex gap-2 mb-4">
            {["fallacies", "bias", "credibility"].map((tab) => (
              <button key={tab} onClick={() => setActiveTab(tab)}
                className={`px-4 py-2 rounded-lg text-sm capitalize ${activeTab === tab ? "bg-[var(--accent)] text-white" : "bg-[var(--bg-secondary)] text-[var(--text-secondary)]"}`}>
                {tab === "fallacies" ? "Most Fallacies" : tab === "bias" ? "Highest Bias" : "Lowest Credibility"}
              </button>
            ))}
          </div>
          <div className="space-y-2">
            {(activeTab === "fallacies" ? report.worst_offenders.most_fallacies :
              activeTab === "bias" ? report.worst_offenders.highest_bias :
              report.worst_offenders.lowest_credibility)?.map((item: any, i: number) => (
              <div key={i} className="p-3 rounded-lg bg-[var(--bg-secondary)] text-sm">
                <span className="font-medium">{item.article_title}</span>
                <span className="text-xs text-[var(--text-secondary)] ml-2">{item.agency}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Credibility Rankings */}
      {report.credibility_ranking && (
        <div className="bg-[var(--bg-card)] rounded-xl border border-[var(--border)] p-6">
          <h2 className="font-semibold mb-4">Credibility Rankings</h2>
          <CredibilityChart
            highest={report.credibility_ranking.highest_credibility || []}
            lowest={report.credibility_ranking.lowest_credibility || []}
          />
        </div>
      )}
    </div>
  );
}
