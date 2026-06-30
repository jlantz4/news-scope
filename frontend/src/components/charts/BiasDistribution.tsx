"use client";

import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from "recharts";

interface BiasDistributionData {
  far_left: { count: number };
  left_leaning: { count: number };
  center: { count: number };
  right_leaning: { count: number };
  far_right: { count: number };
}

const COLORS = ["#3b82f6", "#60a5fa", "#9ca3af", "#f87171", "#ef4444"];
const LABELS = ["Far Left", "Left Leaning", "Center", "Right Leaning", "Far Right"];

export default function BiasDistribution({ data }: { data: BiasDistributionData }) {
  const chartData = [
    { name: "Far Left", count: data.far_left?.count || 0 },
    { name: "Left Leaning", count: data.left_leaning?.count || 0 },
    { name: "Center", count: data.center?.count || 0 },
    { name: "Right Leaning", count: data.right_leaning?.count || 0 },
    { name: "Far Right", count: data.far_right?.count || 0 },
  ];

  return (
    <div className="w-full h-64">
      <ResponsiveContainer>
        <BarChart data={chartData}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
          <XAxis dataKey="name" stroke="var(--text-secondary)" fontSize={11} />
          <YAxis stroke="var(--text-secondary)" />
          <Tooltip contentStyle={{ backgroundColor: "var(--bg-card)", border: "1px solid var(--border)", color: "var(--text-primary)" }} />
          <Bar dataKey="count" name="Articles" radius={[4, 4, 0, 0]}>
            {chartData.map((_, i) => (
              <Cell key={i} fill={COLORS[i]} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
