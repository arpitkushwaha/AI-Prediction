"use client";

import { useQuery } from "@tanstack/react-query";
import { AnimatePresence, motion } from "framer-motion";
import { BarChart2, ExternalLink, Globe, MapPin, TrendingUp, X } from "lucide-react";
import type { HiringHub, NewsItem } from "@/lib/types";
import { api } from "@/lib/api";

function timeAgo(iso: string) {
  const h = Math.floor((Date.now() - new Date(iso).getTime()) / 3600000);
  if (h < 1) return "< 1h"; if (h < 24) return `${h}h`; return `${Math.floor(h/24)}d`;
}

function GrowthBlock({ label, value, icon }: { label: string; value: number; icon: string }) {
  const color = value > 0 ? "#16A34A" : value < 0 ? "#DC2626" : "#D97706";
  const pct   = Math.min(Math.abs(value) / 10, 1) * 100;
  return (
    <div className="p-4 flex-1" style={{ border: "2px solid var(--border)", background: "var(--surface)" }}>
      <div className="font-mono text-[10px] uppercase tracking-widest opacity-40 mb-2">{label} {icon}</div>
      <div className="font-mono text-3xl font-700 mb-3" style={{ color }}>
        {value >= 0 ? "+" : ""}{value.toFixed(1)}%
      </div>
      <div style={{ height: 4, background: "var(--border)", opacity: 0.12 }}>
        <motion.div
          initial={{ width: 0 }}
          animate={{ width: `${pct}%` }}
          transition={{ duration: 0.8, ease: "easeOut" }}
          style={{ height: "100%", background: color }}
        />
      </div>
      <p className="font-mono text-[10px] opacity-30 mt-2">
        {value > 2 ? "Strong growth" : value > 0 ? "Mild growth" : value < -2 ? "Contraction" : "Flat"}
      </p>
    </div>
  );
}

const OFFSHORE_KW = [
  "india","offshore","outsourc","remote india","bengaluru","hyderabad",
  "pune","chennai","noida","bangalore","gurgaon",
];

interface Props {
  open: boolean; onClose: () => void; news: NewsItem[];
  stackName: string; stackKeywords: string[];
  stackId: string;
  job_growth_30d: number; job_growth_90d: number;
  offshoring_score: number; stackColor: string;
}

export default function MarketDrawer({
  open, onClose, news, stackName, stackKeywords, stackId,
  job_growth_30d, job_growth_90d, offshoring_score, stackColor,
}: Props) {
  const { data: hubs } = useQuery({
    queryKey: ["hiringHubs", stackId],
    queryFn: () => api.hiringHubs(stackId),
    enabled: open,
  });

  const offshore = news.filter((n) => OFFSHORE_KW.some((k) => n.title.toLowerCase().includes(k))).slice(0, 8);
  const growth   = news.filter((n) => !OFFSHORE_KW.some((k) => n.title.toLowerCase().includes(k)) && n.sentiment > 0.05).slice(0, 5);

  return (
    <AnimatePresence>
      {open && (
        <>
          <motion.div
            initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
            onClick={onClose}
            className="fixed inset-0 z-40"
            style={{ background: "rgba(17,24,39,0.5)" }}
          />
          <motion.div
            initial={{ x: "100%" }} animate={{ x: 0 }} exit={{ x: "100%" }}
            transition={{ type: "spring", damping: 32, stiffness: 320 }}
            className="fixed right-0 top-0 h-full z-50 w-full max-w-md flex flex-col"
            style={{ background: "var(--bg)", borderLeft: "2px solid var(--border)" }}
          >
            {/* header */}
            <div className="flex items-start justify-between p-5" style={{ borderBottom: "2px solid var(--border)" }}>
              <div>
                <div className="flex items-center gap-2 mb-1">
                  <BarChart2 size={16} style={{ color: stackColor }} />
                  <h2 className="font-display font-900 text-xl uppercase">Market Intelligence</h2>
                </div>
                <p className="font-mono text-xs opacity-40">{stackName} · jobs + offshoring</p>
              </div>
              <button onClick={onClose} className="brut-btn" style={{ padding: "4px 8px" }}>
                <X size={14} />
              </button>
            </div>

            <div className="flex-1 overflow-y-auto px-5 py-4 space-y-6">
              {/* growth cards */}
              <section>
                <div className="font-mono text-[10px] uppercase tracking-widest opacity-40 mb-3 flex items-center gap-2">
                  <TrendingUp size={10} /> Job Market Trends
                </div>
                <div className="flex gap-3">
                  <GrowthBlock label="30-Day" value={job_growth_30d} icon="📈" />
                  <GrowthBlock label="90-Day" value={job_growth_90d} icon="📊" />
                </div>
              </section>

              {/* offshoring meter */}
              <section>
                <div className="font-mono text-[10px] uppercase tracking-widest opacity-40 mb-3 flex items-center gap-2">
                  <Globe size={10} /> Offshoring to India
                </div>
                <div className="p-4" style={{ border: "2px solid var(--border)", background: "var(--surface)" }}>
                  <div className="flex justify-between font-mono text-xs mb-2">
                    <span className="opacity-40 uppercase tracking-wider">Offshore Demand</span>
                    <span className="font-700" style={{ color: offshoring_score > 60 ? "#16A34A" : offshoring_score > 30 ? "#D97706" : "#6B7280" }}>
                      {offshoring_score.toFixed(0)}%
                    </span>
                  </div>
                  <div style={{ height: 8, background: "var(--border)", opacity: 0.12 }}>
                    <motion.div
                      initial={{ width: 0 }}
                      animate={{ width: `${offshoring_score}%` }}
                      transition={{ duration: 0.9, ease: "easeOut" }}
                      style={{ height: "100%", background: stackColor }}
                    />
                  </div>
                  <p className="font-mono text-[10px] opacity-30 mt-2">
                    {offshoring_score > 60 ? "High India-specific demand — strong opportunity" : offshoring_score > 30 ? "Moderate offshore signals" : "Low offshore signal detected"}
                  </p>
                </div>
              </section>

              {/* ── Top Hiring Hubs ──────────────────────────────────── */}
              {hubs && hubs.length > 0 && (
                <section>
                  <div className="font-mono text-[10px] uppercase tracking-widest opacity-40 mb-3 flex items-center gap-2">
                    <MapPin size={10} /> Top Hiring Hubs · India
                  </div>
                  <div style={{ border: "2px solid var(--border)", background: "var(--surface)" }}>
                    {hubs.map((hub, i) => (
                      <div
                        key={hub.city}
                        className="px-4 py-3"
                        style={{ borderBottom: i < hubs.length - 1 ? "1px solid rgba(17,24,39,0.08)" : "none" }}
                      >
                        <div className="flex items-center justify-between mb-1.5">
                          <span className="font-mono text-xs font-700">{hub.city}</span>
                          <span
                            className="font-mono text-sm font-700"
                            style={{ color: hub.pct >= 35 ? stackColor : hub.pct >= 15 ? "#D97706" : "#6B7280" }}
                          >
                            {hub.pct.toFixed(1)}%
                          </span>
                        </div>
                        <div style={{ height: 4, background: "var(--border)", opacity: 0.12 }}>
                          <motion.div
                            initial={{ width: 0 }}
                            animate={{ width: `${hub.pct}%` }}
                            transition={{ duration: 0.6 + i * 0.08, ease: "easeOut" }}
                            style={{
                              height: "100%",
                              background: hub.pct >= 35 ? stackColor : hub.pct >= 15 ? "#D97706" : "#6B7280",
                            }}
                          />
                        </div>
                      </div>
                    ))}
                  </div>
                  <p className="font-mono text-[10px] opacity-30 mt-2">
                    Based on NASSCOM 2024 data · adjusted by live news signals
                  </p>
                </section>
              )}

              {/* offshore news */}
              {offshore.length > 0 && (
                <section>
                  <div className="font-mono text-[10px] uppercase tracking-widest opacity-40 mb-3">India Market Signals ({offshore.length})</div>
                  <div className="space-y-2">
                    {offshore.map((item, i) => (
                      <a key={i} href={item.url} target="_blank" rel="noopener noreferrer"
                        className="flex items-start gap-2 p-3 group transition-opacity hover:opacity-70"
                        style={{ borderLeft: `3px solid ${stackColor}`, background: "var(--surface)" }}
                      >
                        <p className="text-sm font-500 leading-snug flex-1 line-clamp-2">{item.title}</p>
                        <ExternalLink size={11} className="flex-shrink-0 mt-0.5 opacity-30" />
                      </a>
                    ))}
                  </div>
                </section>
              )}

              {/* growth signals */}
              {growth.length > 0 && (
                <section>
                  <div className="font-mono text-[10px] uppercase tracking-widest opacity-40 mb-3">Positive Signals ({growth.length})</div>
                  <div className="space-y-2">
                    {growth.map((item, i) => (
                      <a key={i} href={item.url} target="_blank" rel="noopener noreferrer"
                        className="flex items-start gap-2 p-3 group transition-opacity hover:opacity-70"
                        style={{ borderLeft: "3px solid #16A34A", background: "var(--surface)" }}
                      >
                        <p className="text-sm font-500 leading-snug flex-1 line-clamp-2">{item.title}</p>
                        <ExternalLink size={11} className="flex-shrink-0 mt-0.5 opacity-30" />
                      </a>
                    ))}
                  </div>
                </section>
              )}
            </div>

            <div className="px-5 py-3" style={{ borderTop: "1px solid var(--border)" }}>
              <div className="font-mono text-[10px] uppercase tracking-widest opacity-30 mb-2">Data Sources</div>
              <div className="flex flex-wrap gap-2">
                {([
                  { label: "Google News",  url: "https://news.google.com" },
                  { label: "Inc42",        url: "https://inc42.com" },
                  { label: "YourStory",    url: "https://yourstory.com" },
                  { label: "ET Tech",      url: "https://economictimes.indiatimes.com/tech" },
                  { label: "Livemint",     url: "https://livemint.com" },
                  { label: "NASSCOM",      url: "https://nasscom.in" },
                ] as const).map(({ label, url }) => (
                  <a
                    key={label}
                    href={url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="flex items-center gap-1 font-mono text-[10px] px-2 py-1 transition-opacity hover:opacity-100"
                    style={{ border: "1px solid var(--border)", opacity: 0.5 }}
                  >
                    {label}
                    <ExternalLink size={8} />
                  </a>
                ))}
              </div>
            </div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}
