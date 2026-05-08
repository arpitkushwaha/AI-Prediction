"use client";

import { useQuery } from "@tanstack/react-query";
import { motion } from "framer-motion";
import { useParams, useRouter } from "next/navigation";
import { useState } from "react";
import { ArrowLeft, Brain } from "lucide-react";
import { api } from "@/lib/api";
import SurvivalGauge from "@/components/SurvivalGauge";
import TrendChart from "@/components/TrendChart";
import LayoffDrawer from "@/components/LayoffDrawer";
import RadarMetrics from "@/components/RadarMetrics";
import NewsFeed from "@/components/NewsFeed";
import EconomicContext from "@/components/EconomicContext";
import MetricCard from "@/components/MetricCard";
import LayoffAlert from "@/components/LayoffAlert";
import MarketDrawer from "@/components/MarketDrawer";
import ThemeToggle from "@/components/ThemeToggle";
import LatestDevelopments from "@/components/LatestDevelopments";
import InfoTooltip from "@/components/InfoTooltip";

function RiskBadge({ risk }: { risk: string }) {
  const colors = {
    low:    { bg: "#16A34A", text: "#fff" },
    medium: { bg: "#D97706", text: "#fff" },
    high:   { bg: "#DC2626", text: "#fff" },
  };
  const c = colors[risk as keyof typeof colors] || colors.medium;
  return (
    <span
      className="font-mono text-[10px] font-700 uppercase tracking-widest px-3 py-1.5"
      style={{ background: c.bg, color: c.text, border: "2px solid #111827" }}
    >
      {risk} Layoff Risk
    </span>
  );
}

function TrendBadge({ direction }: { direction: string }) {
  const map = {
    rising:   { color: "#16A34A", label: "↑ RISING" },
    stable:   { color: "#D97706", label: "→ STABLE" },
    declining:{ color: "#DC2626", label: "↓ DECLINING" },
  };
  const c = map[direction as keyof typeof map] || map.stable;
  return <span className="font-mono text-xs font-700" style={{ color: c.color }}>{c.label}</span>;
}

function Section({ title, children, delay = 0, className = "" }: { title?: string; children: React.ReactNode; delay?: number; className?: string }) {
  return (
    <motion.div
      className={className}
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay, duration: 0.3, ease: "easeOut" }}
    >
      {title && (
        <div className="font-mono text-[10px] uppercase tracking-widest opacity-40 mb-3">{title}</div>
      )}
      {children}
    </motion.div>
  );
}

export default function DashboardPage() {
  const params  = useParams();
  const router  = useRouter();
  const stackId = params.stack as string;

  const [layoffOpen, setLayoffOpen] = useState(false);
  const [marketOpen, setMarketOpen] = useState(false);
  const [refreshing, setRefreshing] = useState(false);

  const { data: prediction, isLoading: predLoading } = useQuery({
    queryKey: ["prediction", stackId],
    queryFn: () => api.prediction(stackId),
  });
  const { data: detail, isLoading: detailLoading } = useQuery({
    queryKey: ["stack", stackId],
    queryFn: () => api.stack(stackId),
  });
  const { data: history, isLoading: histLoading } = useQuery({
    queryKey: ["history", stackId],
    queryFn: () => api.history(stackId),
  });
  const { data: economic } = useQuery({
    queryKey: ["economic"],
    queryFn: api.economic,
  });
  const { data: developments } = useQuery({
    queryKey: ["developments", stackId],
    queryFn: () => api.developments(stackId),
  });

  if (predLoading || detailLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center" style={{ background: "var(--bg)" }}>
        <div className="text-center">
          <div className="font-mono text-xs uppercase tracking-widest opacity-40 animate-pulse">
            Analyzing market data...
          </div>
        </div>
      </div>
    );
  }

  if (!prediction || !detail) {
    return (
      <div className="min-h-screen flex items-center justify-center" style={{ background: "var(--bg)" }}>
        <div className="brut p-8 text-center">
          <p className="font-display font-900 text-xl mb-4">Stack not found</p>
          <button onClick={() => router.push("/")} className="brut-btn">← Back to Home</button>
        </div>
      </div>
    );
  }

  const stackColor = detail.color || "#DD614C";

  return (
    <main className="min-h-screen grid-bg" style={{ background: "var(--bg)" }}>
      <LayoffAlert />

      {/* NAV */}
      <nav
        className="flex items-center justify-between px-6 md:px-10 py-4"
        style={{ borderBottom: "2px solid var(--border)" }}
      >
        <button
          onClick={() => router.push("/")}
          className="brut-btn flex items-center gap-2"
        >
          <ArrowLeft size={14} /> Back
        </button>
        <div className="flex items-center gap-3">
          <span className="text-xl leading-none">{detail.icon}</span>
          <span className="font-display font-800 text-base uppercase tracking-wide">{detail.name}</span>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={() => router.push("/compare")}
            className="font-mono text-xs uppercase tracking-widest opacity-40 hover:opacity-100 transition-opacity hidden md:block"
          >
            Compare
          </button>
          <ThemeToggle />
          <RiskBadge risk={prediction.layoff_risk} />
        </div>
      </nav>

      {/* CONTENT */}
      <div className="max-w-7xl mx-auto px-6 md:px-10 py-8 space-y-6">

        {/* TOP: gauge + metrics */}
        <Section delay={0}>
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
            {/* Gauge */}
            <div className="brut p-6 flex flex-col items-center justify-center">
              <div className="flex items-center gap-2 mb-4">
                <span className="font-mono text-[10px] uppercase tracking-widest opacity-40">2-Year Survival</span>
                <InfoTooltip text="Probability this tech stack remains in high demand over the next 2 years. Calculated from job growth trends, news sentiment, GitHub activity, layoff signals, and India macroeconomic indicators." />
              </div>
              <SurvivalGauge value={prediction.survival_pct} confidence={prediction.confidence} />
              <div className="flex items-center gap-4 mt-4">
                <TrendBadge direction={prediction.trend_direction} />
                <span className="font-mono text-xs opacity-30">·</span>
                <span className="font-mono text-xs opacity-40">{Math.round(prediction.confidence * 100)}% confidence</span>
              </div>
            </div>

            {/* Metric cards — 3 cards: job growth spans full width on top */}
            <div className="lg:col-span-2 grid grid-cols-2 gap-4">
              <div className="col-span-2">
                <MetricCard
                  label="Job Growth (30d)" value={prediction.job_growth_30d}
                  format="delta" icon="📈" onClick={() => setMarketOpen(true)}
                  info="Change in job posting volume for this stack over the last 30 days, derived from Google Trends interest and news signal density in India."
                />
              </div>
              <MetricCard
                label="Offshoring Score" value={prediction.offshoring_score}
                format="percent" icon="🌏" description="India offshore demand"
                onClick={() => setMarketOpen(true)}
                info="Percentage of India-specific demand signals detected. High score means strong offshore/outsourcing opportunity — companies globally are actively hiring this stack in India."
              />
              <MetricCard
                label="Layoff Mentions (30d)" value={prediction.features.layoff_mentions_30d}
                format="count" icon="⚠️" invertColor onClick={() => setLayoffOpen(true)}
                info="Count of news articles mentioning layoffs, job cuts, or workforce reductions related to this tech stack in the last 30 days. Higher count = elevated risk signal."
              />
            </div>
          </div>
        </Section>

        {/* AI INSIGHT */}
        <Section delay={0.08}>
          <div className="brut p-6">
            <div className="flex items-center gap-3 mb-4" style={{ borderBottom: "1px solid rgba(17,24,39,0.15)", paddingBottom: 12 }}>
              <Brain size={16} style={{ color: "#DD614C" }} />
              <span className="font-display font-800 uppercase tracking-wide">AI Insight</span>
              <InfoTooltip text="India-specific analysis generated by Llama 3.3 70B (via Groq) from recent news headlines, sentiment scores, job trend signals, and survival probability. Refreshed every 6 hours." side="bottom" />
              <span className="font-mono text-[10px] opacity-30 ml-auto">Groq · Llama 3.3 70B</span>
            </div>
            <p className="font-500 leading-relaxed opacity-70">{prediction.insight}</p>
          </div>
        </Section>

        {/* TREND CHART */}
        <Section delay={0.12}>
          <div className="brut p-6">
            <div className="flex items-center gap-2 mb-4">
              <span className="font-mono text-[10px] uppercase tracking-widest opacity-40">Google Trends — 6M History + 3M Forecast</span>
              <InfoTooltip text="Google Search interest (0–100 normalized) for this stack in India over the past 6 months (solid line), plus a 3-month Prophet model forecast (dashed line) with confidence interval shading." />
            </div>
            {histLoading ? (
              <div className="h-64 flex items-center justify-center">
                <span className="font-mono text-xs uppercase tracking-widest opacity-30 animate-pulse">Loading chart...</span>
              </div>
            ) : history ? (
              <TrendChart history={history.history} forecast={history.forecast} color={stackColor} />
            ) : (
              <div className="h-64 flex items-center justify-center">
                <span className="font-mono text-xs uppercase tracking-widest opacity-30">No trend data yet</span>
              </div>
            )}
          </div>
        </Section>

        {/* RADAR + NEWS */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <Section delay={0.16}>
            <div className="brut p-6">
              <div className="flex items-center gap-2 mb-4">
                <span className="font-mono text-[10px] uppercase tracking-widest opacity-40">Multi-axis Metrics</span>
                <InfoTooltip text="Radar view across 5 dimensions: Survival probability, Job market growth (30d), Offshoring demand, Layoff risk (inverted — higher = safer), and AI disruption threat based on sentiment." />
              </div>
              <RadarMetrics
                survival={prediction.survival_pct}
                jobGrowth={Math.max(0, 50 + prediction.job_growth_30d * 5)}
                offshoring={prediction.offshoring_score}
                layoffRisk={100 - prediction.layoff_risk_score * 100}
                aiThreat={prediction.features.sentiment_30d > 0 ? 30 : 70}
                color={stackColor}
              />
            </div>
          </Section>

          <Section delay={0.2}>
            <div className="brut p-6">
              <div className="flex items-center gap-2 mb-4">
                <span className="font-mono text-[10px] uppercase tracking-widest opacity-40">Latest News &amp; Signals</span>
                <InfoTooltip text="Recent articles from Google News, Inc42, YourStory, and RSS feeds, filtered by stack keywords and scored for sentiment. Green border = positive signal, red = negative, gray = neutral." />
              </div>
              <NewsFeed news={detail.news} />
            </div>
          </Section>
        </div>

        {/* LATEST DEVELOPMENTS + ECONOMIC CONTEXT */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 items-start">
          <Section delay={0.24}>
            <LatestDevelopments
              developments={developments ?? []}
              stackName={detail.name}
            />
          </Section>
          <Section delay={0.26}>
            <EconomicContext economic={economic ?? null} />
          </Section>
        </div>

        {/* FOOTER */}
        <div
          className="flex items-center justify-between py-4"
          style={{ borderTop: "1px solid rgba(17,24,39,0.15)" }}
        >
          <span className="font-mono text-[10px] uppercase tracking-widest opacity-30">
            Data refreshes hourly · Predictions every 6h
          </span>
          <button
            onClick={async () => {
              setRefreshing(true);
              try {
                await api.triggerIngest();
                await new Promise(r => setTimeout(r, 8000));
                window.location.reload();
              } finally {
                setRefreshing(false);
              }
            }}
            disabled={refreshing}
            className="font-mono text-[10px] uppercase tracking-widest transition-opacity"
            style={{ color: "#DD614C", opacity: refreshing ? 1 : 0.4 }}
          >
            {refreshing ? "⟳ Ingesting data..." : "Force refresh"}
          </button>
        </div>
      </div>

      <LayoffDrawer
        open={layoffOpen} onClose={() => setLayoffOpen(false)}
        news={detail.news} stackName={detail.name}
        stackKeywords={detail.keywords}
        layoffCount={prediction.features.layoff_mentions_30d}
        stackColor={stackColor}
      />
      <MarketDrawer
        open={marketOpen} onClose={() => setMarketOpen(false)}
        news={detail.news} stackName={detail.name}
        stackKeywords={detail.keywords} stackId={stackId}
        job_growth_30d={prediction.job_growth_30d}
        job_growth_90d={prediction.job_growth_90d}
        offshoring_score={prediction.offshoring_score}
        stackColor={stackColor}
      />
    </main>
  );
}
