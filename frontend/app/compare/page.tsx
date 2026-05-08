"use client";

import { useQuery } from "@tanstack/react-query";
import { motion } from "framer-motion";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { ArrowLeft, ArrowLeftRight } from "lucide-react";
import { api } from "@/lib/api";
import SurvivalGauge from "@/components/SurvivalGauge";
import MetricCard from "@/components/MetricCard";
import RadarMetrics from "@/components/RadarMetrics";
import type { Stack } from "@/lib/types";

function StackPicker({
  stacks,
  value,
  onChange,
  label,
}: {
  stacks: Stack[];
  value: string;
  onChange: (id: string) => void;
  label: string;
}) {
  return (
    <div>
      <label className="block text-muted text-xs mb-2 font-medium">{label}</label>
      <select
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="w-full bg-card border border-border rounded-xl px-4 py-3 text-white focus:outline-none focus:border-accent/50 transition-colors"
      >
        <option value="">Select a stack...</option>
        {stacks.map((s) => (
          <option key={s.id} value={s.id}>
            {s.icon} {s.name}
          </option>
        ))}
      </select>
    </div>
  );
}

function StatRow({ label, a, b, format = "number" }: { label: string; a: number; b: number; format?: string }) {
  const aWins = a > b;
  return (
    <div className="flex items-center gap-4 py-3 border-b border-border/30 last:border-0">
      <span className="text-muted text-sm w-40 flex-shrink-0">{label}</span>
      <span className={`text-sm font-semibold flex-1 text-right ${aWins ? "text-success" : "text-white"}`}>
        {format === "percent" ? `${a.toFixed(1)}%` : a.toFixed(1)}
        {aWins && " ✓"}
      </span>
      <ArrowLeftRight size={14} className="text-muted flex-shrink-0" />
      <span className={`text-sm font-semibold flex-1 ${!aWins ? "text-success" : "text-white"}`}>
        {format === "percent" ? `${b.toFixed(1)}%` : b.toFixed(1)}
        {!aWins && " ✓"}
      </span>
    </div>
  );
}

export default function ComparePage() {
  const router = useRouter();
  const [stackA, setStackA] = useState("react-frontend");
  const [stackB, setStackB] = useState("java-spring");

  const { data: stacks = [] } = useQuery({ queryKey: ["stacks"], queryFn: api.stacks });

  const enabled = Boolean(stackA && stackB && stackA !== stackB);
  const { data: comparison, isLoading } = useQuery({
    queryKey: ["compare", stackA, stackB],
    queryFn: () => api.compare(stackA, stackB),
    enabled,
  });

  const sa = stacks.find((s) => s.id === stackA);
  const sb = stacks.find((s) => s.id === stackB);

  return (
    <main className="min-h-screen bg-bg">
      <div className="absolute inset-0 overflow-hidden pointer-events-none">
        <div className="absolute top-1/4 left-1/4 w-[500px] h-[500px] rounded-full bg-accent/5 blur-3xl" />
        <div className="grid-bg absolute inset-0 opacity-30" />
      </div>

      <nav className="relative z-10 flex items-center justify-between px-8 py-5 border-b border-border/50">
        <button
          onClick={() => router.push("/")}
          className="flex items-center gap-2 text-muted hover:text-white transition-colors"
        >
          <ArrowLeft size={18} />
          Back
        </button>
        <span className="font-bold text-white">Stack Comparison</span>
        <div />
      </nav>

      <div className="relative z-10 max-w-5xl mx-auto px-8 py-10 space-y-8">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="glass rounded-2xl p-6 grid grid-cols-1 md:grid-cols-2 gap-6"
        >
          <StackPicker stacks={stacks} value={stackA} onChange={setStackA} label="STACK A" />
          <StackPicker stacks={stacks} value={stackB} onChange={setStackB} label="STACK B" />
        </motion.div>

        {isLoading && enabled && (
          <div className="text-center py-12">
            <div className="w-12 h-12 border-2 border-accent border-t-transparent rounded-full animate-spin mx-auto mb-4" />
            <p className="text-muted">Comparing stacks...</p>
          </div>
        )}

        {comparison && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="space-y-6"
          >
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              {[
                { data: comparison.stack_a, stack: sa },
                { data: comparison.stack_b, stack: sb },
              ].map(({ data, stack }, i) => (
                <div key={i} className="glass rounded-2xl p-6 text-center">
                  <div className="text-3xl mb-2">{stack?.icon}</div>
                  <h3 className="font-semibold text-white text-lg mb-4">{data.name}</h3>
                  <SurvivalGauge
                    value={data.survival_pct}
                    confidence={data.confidence}
                    
                    size="sm"
                  />
                  <div className="mt-3 text-muted text-sm">
                    Trend:{" "}
                    <span
                      className={
                        data.trend_direction === "rising"
                          ? "text-success"
                          : data.trend_direction === "declining"
                          ? "text-danger"
                          : "text-warning"
                      }
                    >
                      {data.trend_direction}
                    </span>
                  </div>
                </div>
              ))}
            </div>

            <div className="glass rounded-2xl p-6">
              <h3 className="font-semibold text-white mb-4">Head-to-Head Metrics</h3>
              <div className="flex items-center justify-between mb-2 text-xs font-semibold text-muted">
                <span>Metric</span>
                <div className="flex items-center gap-16">
                  <span style={{ color: comparison.stack_a.color }}>{comparison.stack_a.name}</span>
                  <span style={{ color: comparison.stack_b.color }}>{comparison.stack_b.name}</span>
                </div>
              </div>
              <StatRow
                label="Survival %"
                a={comparison.stack_a.survival_pct}
                b={comparison.stack_b.survival_pct}
                format="percent"
              />
              <StatRow
                label="Offshoring Score"
                a={comparison.stack_a.offshoring_score}
                b={comparison.stack_b.offshoring_score}
                format="percent"
              />
              <StatRow
                label="Job Growth (30d)"
                a={comparison.stack_a.job_growth_30d}
                b={comparison.stack_b.job_growth_30d}
              />
              <StatRow
                label="Job Growth (90d)"
                a={comparison.stack_a.job_growth_90d}
                b={comparison.stack_b.job_growth_90d}
              />
            </div>

            <div className="glass rounded-2xl p-6">
              <h3 className="font-semibold text-white mb-4">Radar Comparison</h3>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                {[comparison.stack_a, comparison.stack_b].map((d, i) => (
                  <div key={i}>
                    <div className="text-center text-sm text-muted mb-2">{d.name}</div>
                    <RadarMetrics
                      survival={d.survival_pct}
                      jobGrowth={Math.max(0, 50 + d.job_growth_30d * 5)}
                      offshoring={d.offshoring_score}
                      layoffRisk={100 - d.layoff_risk_score * 100}
                      aiThreat={50}
                      color={d.color}
                    />
                  </div>
                ))}
              </div>
            </div>
          </motion.div>
        )}

        {!enabled && (
          <div className="text-center py-12 text-muted">
            Select two different stacks above to compare
          </div>
        )}
      </div>
    </main>
  );
}
