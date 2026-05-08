"use client";

import { TrendingDown, TrendingUp, Minus } from "lucide-react";
import InfoTooltip from "./InfoTooltip";
import type { EconomicData } from "@/lib/types";

function StatRow({
  label, value, unit, up, neutral = false, sub,
}: {
  label: string; value: string | number; unit: string; up: boolean; neutral?: boolean; sub?: string;
}) {
  const color = neutral ? "#6B7280" : up ? "#16A34A" : "#DC2626";
  const Icon  = neutral ? Minus : up ? TrendingUp : TrendingDown;
  const display = typeof value === "number" ? value.toFixed(1) : value;
  return (
    <div
      className="flex items-center justify-between p-4"
      style={{ borderBottom: "1px solid rgba(17,24,39,0.12)" }}
    >
      <div>
        <div className="font-mono text-[10px] uppercase tracking-widest opacity-40 mb-1">{label}</div>
        <div className="font-mono font-700 text-xl" style={{ color }}>
          {display}<span className="text-sm opacity-50 font-400"> {unit}</span>
        </div>
        {sub && <div className="font-mono text-[10px] opacity-30 mt-0.5">{sub}</div>}
      </div>
      <Icon size={20} style={{ color }} />
    </div>
  );
}

function NiftyBlock({ nifty }: { nifty: NonNullable<EconomicData["nifty_it"]> }) {
  const color = nifty.up ? "#16A34A" : "#DC2626";
  const Icon  = nifty.up ? TrendingUp : TrendingDown;
  const sign  = nifty.change_30d >= 0 ? "+" : "";
  return (
    <div className="flex items-center justify-between p-4"
         style={{ borderBottom: "1px solid rgba(17,24,39,0.12)" }}>
      <div>
        <div className="font-mono text-[10px] uppercase tracking-widest opacity-40 mb-1">Nifty IT</div>
        <div className="font-mono font-700 text-xl" style={{ color }}>
          {nifty.value ? nifty.value.toLocaleString("en-IN", { maximumFractionDigits: 0 }) : nifty.label}
          {nifty.value && <span className="text-sm opacity-50 font-400"> pts</span>}
        </div>
        <div className="font-mono text-[10px] mt-0.5" style={{ color }}>
          {sign}{nifty.change_30d.toFixed(1)}% (30d)
        </div>
      </div>
      <Icon size={20} style={{ color }} />
    </div>
  );
}

export default function EconomicContext({ economic }: { economic: EconomicData | null }) {
  const gdp   = economic?.india_gdp_growth?.value   ?? 6.5;
  const unem  = economic?.india_unemployment?.value ?? 7.2;
  const rbi   = economic?.rbi_repo_rate?.value       ?? 6.25;
  const nifty = economic?.nifty_it;
  const funding = economic?.india_startup_funding;

  // Derive IT sector health from Nifty IT if available
  const itLabel = nifty?.label ?? "Strong";
  const itUp    = nifty?.up    ?? true;

  return (
    <div className="brut">
      <div
        className="flex items-center justify-between px-5 py-4"
        style={{ borderBottom: "2px solid var(--border)" }}
      >
        <div className="flex items-center gap-2">
          <h3 className="font-display font-800 text-lg uppercase tracking-wide">India Economic Context</h3>
          <InfoTooltip text="Macro indicators shaping India's IT job market: GDP growth (World Bank), unemployment rate (ILO), RBI repo rate (monetary policy), Nifty IT index (NSE live price + 30d change), and startup funding sentiment (Inc42 / YourStory)." side="bottom" />
        </div>
        <div className="flex items-center gap-3">
          {nifty?.value && (
            <span className="font-mono text-xs opacity-40">NSE Live</span>
          )}
          <span className="font-mono text-xs opacity-40">World Bank · RBI</span>
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 divide-x divide-gray-900/10">
        <StatRow
          label="GDP Growth"
          value={gdp}
          unit="%"
          up={gdp > 5}
          sub={economic?.india_gdp_growth?.date?.slice(0, 4) ?? "2024"}
        />
        <StatRow
          label="Unemployment"
          value={unem}
          unit="%"
          up={unem < 7}
          sub="ILO / World Bank"
        />
        <StatRow
          label="RBI Repo Rate"
          value={rbi}
          unit="%"
          up={rbi < 6.5}
          neutral={rbi >= 6 && rbi <= 7}
          sub={economic?.rbi_repo_rate?.date ?? ""}
        />
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 divide-x divide-gray-900/10">
        {nifty ? (
          <NiftyBlock nifty={nifty} />
        ) : (
          <div className="flex items-center justify-between p-4"
               style={{ borderBottom: "1px solid rgba(17,24,39,0.12)" }}>
            <div>
              <div className="font-mono text-[10px] uppercase tracking-widest opacity-40 mb-1">IT Sector</div>
              <div className="font-mono font-700 text-xl" style={{ color: itUp ? "#16A34A" : "#DC2626" }}>{itLabel}</div>
              <div className="font-mono text-[10px] opacity-30">NASSCOM</div>
            </div>
            {itUp ? <TrendingUp size={20} color="#16A34A" /> : <TrendingDown size={20} color="#DC2626" />}
          </div>
        )}

        <div className="flex items-center justify-between p-4"
             style={{ borderBottom: "1px solid rgba(17,24,39,0.12)" }}>
          <div>
            <div className="font-mono text-[10px] uppercase tracking-widest opacity-40 mb-1">Startup Funding</div>
            <div
              className="font-mono font-700 text-xl"
              style={{ color: funding?.label === "High" ? "#16A34A" : funding?.label === "Moderate" ? "#D97706" : "#6B7280" }}
            >
              {funding?.label ?? "Moderate"}
            </div>
            <div className="font-mono text-[10px] opacity-30">Inc42 · YourStory</div>
          </div>
          {(funding?.label === "High") ? (
            <TrendingUp size={20} color="#16A34A" />
          ) : (
            <Minus size={20} color="#D97706" />
          )}
        </div>
      </div>

      <div className="px-5 py-4" style={{ borderTop: "1px solid rgba(17,24,39,0.1)" }}>
        <p className="font-mono text-xs opacity-40 leading-relaxed">
          India IT = global offshoring hub. GDP &gt; 6% → strong MNC hiring.
          {nifty?.value
            ? ` Nifty IT at ${nifty.value.toLocaleString("en-IN", { maximumFractionDigits: 0 })} (${nifty.change_30d >= 0 ? "+" : ""}${nifty.change_30d.toFixed(1)}% 30d). `
            : " "}
          RBI rate {rbi}% — {rbi < 6 ? "accommodative" : rbi < 7 ? "neutral" : "restrictive"} stance.
        </p>
      </div>
    </div>
  );
}
