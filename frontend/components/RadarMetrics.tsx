"use client";

import {
  PolarAngleAxis, PolarGrid, Radar,
  RadarChart, ResponsiveContainer, Tooltip,
} from "recharts";

interface Props {
  survival: number;
  jobGrowth: number;
  offshoring: number;
  layoffRisk: number;
  aiThreat: number;
  color?: string;
}

export default function RadarMetrics({ survival, jobGrowth, offshoring, layoffRisk, aiThreat, color = "#DD614C" }: Props) {
  const data = [
    { axis: "Survival",     value: survival },
    { axis: "Job Growth",   value: jobGrowth },
    { axis: "Offshoring",   value: offshoring },
    { axis: "Layoff Safety",value: layoffRisk },
    { axis: "AI Resilience",value: aiThreat },
  ];

  return (
    <ResponsiveContainer width="100%" height={260}>
      <RadarChart cx="50%" cy="50%" outerRadius="75%" data={data}>
        <PolarGrid stroke="var(--border)" strokeOpacity={0.2} />
        <PolarAngleAxis
          dataKey="axis"
          tick={{
            fill: "var(--text)",
            fontSize: 11,
            fontWeight: 700,
            fontFamily: "JetBrains Mono, monospace",
          }}
        />
        <Radar
          name="Score"
          dataKey="value"
          stroke={color}
          fill={color}
          fillOpacity={0.12}
          strokeWidth={2}
          animationDuration={900}
        />
        <Tooltip
          contentStyle={{
            background: "var(--bg)",
            border: "2px solid var(--border)",
            boxShadow: "var(--shadow-sm)",
            borderRadius: 0,
            fontFamily: "JetBrains Mono, monospace",
            fontSize: 12,
            color: "var(--text)",
          }}
          formatter={(v: number) => [`${v.toFixed(1)}`, "Score"]}
        />
      </RadarChart>
    </ResponsiveContainer>
  );
}
