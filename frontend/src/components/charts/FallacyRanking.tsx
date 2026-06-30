"use client";

import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from "recharts";

interface FallacyData {
  type: string;
  count: number;
}

export default function FallacyRanking({ data }: { data: FallacyData[] }) {
  const chartData = data.slice(0, 10).map((d) => ({
    name: d.type.replace(/_/g, " "),
    count: d.count,
  }));

  return (
    <div className="w-full h-80">
      <ResponsiveContainer>
        <BarChart data={chartData} layout="vertical" margin={{ left: 120, right: 20 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
          <XAxis type="number" stroke="var(--text-secondary)" />
          <YAxis type="category" dataKey="name" width={110} stroke="var(--text-secondary)" fontSize={11} />
          <Tooltip contentStyle={{ backgroundColor: "var(--bg-card)", border: "1px solid var(--border)", color: "var(--text-primary)" }} />
          <Bar dataKey="count" name="Occurrences" fill="var(--accent)" radius={[0, 4, 4, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
