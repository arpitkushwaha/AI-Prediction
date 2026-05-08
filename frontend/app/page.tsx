"use client";

import { useQuery } from "@tanstack/react-query";
import { motion } from "framer-motion";
import { useRouter } from "next/navigation";
import { Activity, AlertTriangle, TrendingUp, Zap } from "lucide-react";
import { api } from "@/lib/api";
import type { Stack } from "@/lib/types";
import LayoffAlert from "@/components/LayoffAlert";
import ThemeToggle from "@/components/ThemeToggle";

const STATS = [
  { icon: TrendingUp, label: "Stacks Tracked", value: "6",    color: "#DD614C" },
  { icon: Activity,   label: "Data Sources",   value: "13+",  color: "#DAA144" },
  { icon: Zap,        label: "India-Specific", value: "100%", color: "#16A34A" },
  { icon: AlertTriangle, label: "Layoff Signals", value: "Live", color: "#DC2626" },
];

function StackCard({ stack, index }: { stack: Stack; index: number }) {
  const router = useRouter();
  return (
    <motion.button
      initial={{ opacity: 0, y: 24 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.06, duration: 0.35, ease: "easeOut" }}
      whileHover={{ y: -4 }}
      whileTap={{ scale: 0.98 }}
      onClick={() => router.push(`/dashboard/${stack.id}`)}
      className="brut w-full text-left group p-6 transition-all duration-150 hover:bg-gray-900 hover:text-white"
    >
      <div className="flex items-start justify-between mb-5">
        <span className="text-4xl leading-none">{stack.icon}</span>
        <span
          className="w-3 h-3 rounded-full mt-1"
          style={{ background: stack.color }}
        />
      </div>
      <div
        className="font-mono text-xs uppercase tracking-widest mb-2 opacity-50"
        style={{ color: stack.color }}
      >
        {stack.id}
      </div>
      <h3 className="font-display text-xl font-800 leading-tight mb-1">
        {stack.name}
      </h3>
      <p className="text-sm opacity-60 mb-5 leading-snug">{stack.description}</p>
      <span className="font-mono text-xs font-700 uppercase tracking-wider opacity-0 group-hover:opacity-100 transition-opacity" style={{ color: stack.color }}>
        View Prediction →
      </span>
    </motion.button>
  );
}

export default function LandingPage() {
  const { data: stacks = [], isLoading } = useQuery({
    queryKey: ["stacks"],
    queryFn: api.stacks,
  });

  return (
    <main className="min-h-screen grid-bg" style={{ background: "var(--bg)" }}>
      <LayoffAlert />

      {/* NAV */}
      <nav
        className="flex items-center justify-between px-6 md:px-10 py-4"
        style={{ borderBottom: "2px solid var(--border)" }}
      >
        <div className="flex items-center gap-3">
          <span className="text-xl">🇮🇳</span>
          <span className="font-display font-900 text-xl tracking-tight">TECHPULSE</span>
          <span
            className="font-mono text-xs px-2 py-0.5 font-700"
            style={{ background: "#DD614C", color: "#fff" }}
          >
            INDIA
          </span>
        </div>
        <div className="flex items-center gap-4">
          <a
            href="/compare"
            className="font-mono text-xs uppercase tracking-widest opacity-60 hover:opacity-100 transition-opacity"
          >
            Compare
          </a>
          <div className="flex items-center gap-1.5">
            <span className="w-2 h-2 rounded-full bg-success animate-pulse-slow" />
            <span className="font-mono text-xs text-success font-700">LIVE</span>
          </div>
          <ThemeToggle />
        </div>
      </nav>

      {/* HERO */}
      <section className="px-6 md:px-10 pt-20 pb-16 max-w-6xl mx-auto">
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ duration: 0.5 }}
        >
          <div
            className="inline-flex items-center gap-2 font-mono text-xs font-700 uppercase tracking-widest px-3 py-1.5 mb-10"
            style={{ border: "2px solid var(--border)", background: "#DD614C", color: "#fff" }}
          >
            <Zap size={12} />
            AI-powered · Real-time · India-specific
          </div>

          <h1 className="font-display font-900 leading-none mb-8" style={{ fontSize: "clamp(3rem, 10vw, 7rem)" }}>
            WILL YOUR<br />
            <span style={{ color: "#DD614C" }}>TECH STACK</span><br />
            SURVIVE?
          </h1>

          <p className="text-lg md:text-xl opacity-60 max-w-xl mb-16 leading-relaxed font-500">
            India-specific AI predictions for tech career survival. Real-time news,
            layoff signals, Google Trends, and economic data.
          </p>
        </motion.div>

        {/* STAT CARDS */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-20">
          {STATS.map((s, i) => (
            <motion.div
              key={s.label}
              initial={{ opacity: 0, y: 16 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.1 + i * 0.07 }}
              className="brut p-5"
            >
              <s.icon size={18} style={{ color: s.color }} className="mb-3" />
              <div
                className="font-mono text-3xl font-700 mb-1"
                style={{ color: s.color }}
              >
                {s.value}
              </div>
              <div className="font-mono text-xs uppercase tracking-widest opacity-50">
                {s.label}
              </div>
            </motion.div>
          ))}
        </div>

        {/* STACK SELECTOR */}
        <div style={{ borderTop: "2px solid var(--border)" }} className="pt-12">
          <div className="flex items-baseline gap-6 mb-8">
            <h2 className="font-display font-900 text-3xl">SELECT YOUR STACK</h2>
            <span className="font-mono text-xs uppercase tracking-widest opacity-40">
              Full AI survival analysis
            </span>
          </div>

          {isLoading ? (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
              {[...Array(6)].map((_, i) => (
                <div key={i} className="brut p-6 animate-pulse">
                  <div className="h-8 w-8 mb-5" style={{ background: "var(--border)", opacity: 0.15 }} />
                  <div className="h-5 mb-2" style={{ background: "var(--border)", opacity: 0.1, width: "70%" }} />
                  <div className="h-4" style={{ background: "var(--border)", opacity: 0.08, width: "50%" }} />
                </div>
              ))}
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
              {stacks.map((stack, i) => (
                <StackCard key={stack.id} stack={stack} index={i} />
              ))}
            </div>
          )}
        </div>
      </section>

      {/* FOOTER */}
      <footer
        className="px-6 md:px-10 py-6 mt-8"
        style={{ borderTop: "2px solid var(--border)" }}
      >
        <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-2 max-w-6xl mx-auto">
          <p className="font-mono text-xs uppercase tracking-widest opacity-40">
            NewsAPI · GDELT · HN · Google Trends · layoffs.fyi · World Bank · GitHub
          </p>
          <p className="font-mono text-xs opacity-40">
            AI by Groq / Llama 3.3 70B
          </p>
        </div>
      </footer>
    </main>
  );
}
