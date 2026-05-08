"use client";

import { motion, useMotionValue, useTransform, animate } from "framer-motion";
import { useEffect } from "react";
import InfoTooltip from "./InfoTooltip";

interface Props {
  label: string;
  value: number;
  format: "delta" | "percent" | "count";
  icon: string;
  description?: string;
  info?: string;
  invertColor?: boolean;
  onClick?: () => void;
}

function formatValue(v: number, format: string): string {
  if (format === "delta")   return `${v >= 0 ? "+" : ""}${v.toFixed(1)}`;
  if (format === "percent") return `${v.toFixed(0)}%`;
  return v.toFixed(0);
}

function getColor(v: number, format: string, invert: boolean): string {
  if (format === "count") {
    return v === 0 ? "#16A34A" : v < 3 ? "#D97706" : "#DC2626";
  }
  const pos = invert ? v < 0 : v > 0;
  const neg = invert ? v > 0 : v < 0;
  if (pos) return "#16A34A";
  if (neg) return "#DC2626";
  return "#D97706";
}

export default function MetricCard({
  label, value, format, icon, description, info, invertColor = false, onClick,
}: Props) {
  const motionVal = useMotionValue(0);
  const displayVal = useTransform(motionVal, (v) => formatValue(v, format));

  useEffect(() => {
    const c = animate(motionVal, value, { duration: 0.9, ease: "easeOut" });
    return c.stop;
  }, [value, motionVal]);

  const color = getColor(value, format, invertColor);

  return (
    <motion.div
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      whileHover={onClick ? { y: -3 } : {}}
      whileTap={onClick ? { scale: 0.98 } : {}}
      onClick={onClick}
      className={`brut p-5 relative ${onClick ? "cursor-pointer" : ""}`}
      style={onClick ? { borderLeftColor: color, borderLeftWidth: 4 } : {}}
    >
      <div className="flex items-start justify-between mb-3">
        <span className="text-2xl">{icon}</span>
        {info && (
          <span onClick={(e) => e.stopPropagation()}>
            <InfoTooltip text={info} side="top" />
          </span>
        )}
      </div>
      <div className="font-mono text-xs uppercase tracking-widest opacity-50 mb-2">{label}</div>
      <motion.div
        className="font-mono text-3xl font-700"
        style={{ color }}
      >
        {displayVal}
      </motion.div>
      {description && (
        <p className="font-mono text-xs opacity-40 mt-2 leading-snug">{description}</p>
      )}
      {onClick && (
        <p className="font-mono text-xs font-700 mt-3 uppercase tracking-wider" style={{ color }}>
          Details →
        </p>
      )}
    </motion.div>
  );
}
