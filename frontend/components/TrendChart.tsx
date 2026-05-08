"use client";

import {
  Area, AreaChart, CartesianGrid, ReferenceLine,
  ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import type { TrendPoint } from "@/lib/types";

interface Props {
  history: TrendPoint[];
  forecast: TrendPoint[];
  color?: string;
}

function CustomTooltip({ active, payload, label }: any) {
  if (!active || !payload?.length) return null;
  const d = payload[0];
  const isForecast = d?.payload?.isForecast;
  return (
    <div style={{
      background: "var(--bg)",
      border: "2px solid var(--border)",
      boxShadow: "var(--shadow-sm)",
      padding: "10px 14px",
      fontFamily: "JetBrains Mono, monospace",
      fontSize: 12,
    }}>
      <div style={{ color: "var(--muted)", marginBottom: 4 }}>{label}</div>
      <div style={{ color: "var(--text)", fontWeight: 700 }}>
        {d?.value?.toFixed(1)}<span style={{ color: "var(--muted)", fontWeight: 400 }}> / 100</span>
      </div>
      <div style={{ color: isForecast ? "#DD614C" : "#16A34A", fontSize: 10, marginTop: 4, textTransform: "uppercase", letterSpacing: "0.1em" }}>
        {isForecast ? "Forecast" : "Historical"}
      </div>
    </div>
  );
}

export default function TrendChart({ history, forecast, color = "#DD614C" }: Props) {
  const histData  = history.map((h) => ({ ...h, isForecast: false }));
  const fcastData = forecast.map((f) => ({ ...f, isForecast: true }));
  const combined  = [...histData, ...fcastData];
  const lastHistDate = histData[histData.length - 1]?.date;

  return (
    <ResponsiveContainer width="100%" height={280}>
      <AreaChart data={combined} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
        <defs>
          <linearGradient id="histGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="5%"  stopColor={color} stopOpacity={0.18} />
            <stop offset="95%" stopColor={color} stopOpacity={0} />
          </linearGradient>
        </defs>
        <CartesianGrid strokeDasharray="4 4" stroke="var(--border)" strokeOpacity={0.12} vertical={false} />
        <XAxis
          dataKey="date"
          tick={{ fill: "var(--muted)", fontSize: 10, fontFamily: "JetBrains Mono, monospace" }}
          tickLine={false}
          axisLine={{ stroke: "var(--border)", strokeOpacity: 0.2 }}
          tickFormatter={(v) => v.slice(0, 7)}
          interval="preserveStartEnd"
        />
        <YAxis
          domain={[0, 100]}
          tick={{ fill: "var(--muted)", fontSize: 10, fontFamily: "JetBrains Mono, monospace" }}
          tickLine={false}
          axisLine={false}
        />
        <Tooltip content={<CustomTooltip />} />
        {lastHistDate && (
          <ReferenceLine
            x={lastHistDate}
            stroke="var(--border)"
            strokeOpacity={0.3}
            strokeDasharray="4 4"
            label={{ value: "NOW", fill: "var(--muted)", fontSize: 9, fontFamily: "JetBrains Mono, monospace" }}
          />
        )}
        <Area
          type="monotone"
          dataKey="value"
          stroke={color}
          strokeWidth={2.5}
          fill="url(#histGrad)"
          dot={false}
          activeDot={{ r: 5, fill: color, stroke: "var(--bg)", strokeWidth: 2 }}
          animationDuration={1000}
          connectNulls
        />
      </AreaChart>
    </ResponsiveContainer>
  );
}
