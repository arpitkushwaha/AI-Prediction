"use client";

import { motion, useMotionValue, useTransform, animate } from "framer-motion";
import { useEffect } from "react";

interface Props {
  value: number;
  confidence: number;
  size?: "sm" | "md";
}

function getColor(v: number): string {
  if (v >= 75) return "#16A34A";
  if (v >= 50) return "#D97706";
  return "#DC2626";
}

function getLabel(v: number): string {
  if (v >= 85) return "Very Safe";
  if (v >= 70) return "Safe";
  if (v >= 55) return "Moderate";
  if (v >= 40) return "At Risk";
  return "Endangered";
}

export default function SurvivalGauge({ value, confidence, size = "md" }: Props) {
  const isSmall = size === "sm";
  const R  = isSmall ? 70 : 100;
  const cx = isSmall ? 90  : 130;
  const cy = isSmall ? 85  : 120;
  const svgW = isSmall ? 180 : 260;
  const svgH = isSmall ? 110 : 155;
  const sw = isSmall ? 10 : 14;

  const arcLen = Math.PI * R;
  const color  = getColor(value);

  const motionVal  = useMotionValue(0);
  const displayVal = useTransform(motionVal, (v) => Math.round(v));

  useEffect(() => {
    const c = animate(motionVal, value, { duration: 1.2, ease: "easeOut" });
    return c.stop;
  }, [value, motionVal]);

  const progress = (value / 100) * arcLen;

  return (
    <div className="flex flex-col items-center">
      <svg width={svgW} height={svgH} viewBox={`0 0 ${svgW} ${svgH}`}>
        {/* track */}
        <path
          d={`M ${cx - R} ${cy} A ${R} ${R} 0 0 1 ${cx + R} ${cy}`}
          fill="none"
          stroke="var(--border)"
          strokeOpacity={0.15}
          strokeWidth={sw}
          strokeLinecap="butt"
        />
        {/* fill */}
        <motion.path
          d={`M ${cx - R} ${cy} A ${R} ${R} 0 0 1 ${cx + R} ${cy}`}
          fill="none"
          stroke={color}
          strokeWidth={sw}
          strokeLinecap="butt"
          strokeDasharray={`${arcLen} ${arcLen}`}
          initial={{ strokeDashoffset: arcLen }}
          animate={{ strokeDashoffset: arcLen - progress }}
          transition={{ duration: 1.2, ease: "easeOut" }}
        />
        {/* value */}
        <text
          x={cx} y={cy - (isSmall ? 6 : 8)}
          textAnchor="middle"
          fontFamily="JetBrains Mono, monospace"
          fontWeight="700"
          fill="var(--text)"
          fontSize={isSmall ? 30 : 44}
        >
          <motion.tspan>{displayVal}</motion.tspan>
          <tspan fill={color} fontSize={isSmall ? 16 : 22}>%</tspan>
        </text>
        {/* label */}
        <text
          x={cx} y={cy + (isSmall ? 10 : 16)}
          textAnchor="middle"
          fontFamily="JetBrains Mono, monospace"
          fontWeight="700"
          fill={color}
          fontSize={isSmall ? 9 : 11}
          letterSpacing="0.12em"
        >
          {getLabel(value).toUpperCase()}
        </text>
        {/* scale */}
        <text x={cx - R} y={cy + 20} textAnchor="middle" fill="var(--muted)" fontSize={9} fontFamily="JetBrains Mono, monospace">0</text>
        <text x={cx + R} y={cy + 20} textAnchor="middle" fill="var(--muted)" fontSize={9} fontFamily="JetBrains Mono, monospace">100</text>
      </svg>
    </div>
  );
}
