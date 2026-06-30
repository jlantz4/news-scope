"use client";

import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from "recharts";

interface AgencyData {
  agency: string;
  avg_credibility: number;
  avg_bias_score: number;
  article_count: number;
}

export default function AgencyChart({ data }: { data: AgencyData[] }) {
  const chartData = data.map((d) => ({
    name: d.agency,
    credibility: Math.round(d.avg_credibility * 100),
    articles: d.article_count,
  }));

  return (
    <div className="w-full h-80">
      <ResponsiveContainer>
        <BarChart data={chartData} layout="vertical" margin={{ left: 100, right: 20 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
          <XAxis type="number" domain={[0, 100]} stroke="var(--text-secondary)" />
          <YAxis type="category" dataKey="name" width={90} stroke="var(--text-secondary)" fontSize={12} />
          <Tooltip
            contentStyle={{ backgroundColor: "var(--bg-card)", border: "1px solid var(--border)", color: "var(--text-primary)" }}
          />
          <Bar dataKey="credibility" name="Credibility %" radius={[0, 4, 4, 0]}>
            {chartData.map((entry, i) => (
              <Cell key={i} fill={entry.credibility >= 70 ? "#22c55e" : entry.credibility >= 40 ? "#f59e0b" : "#ef4444"} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
