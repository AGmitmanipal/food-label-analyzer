"use client";

import { useMemo, useState } from "react";
import { Calculator, AlertTriangle } from "lucide-react";
import type { AnalysisResponse } from "@/types/nutrition";
import { cn, formatAmount } from "@/lib/utils";

interface PortionCalculatorProps {
  report: AnalysisResponse;
}

type PresetMode = "half" | "one" | "two" | "packet" | "custom";

const DISPLAY_KEYS: { key: string; label: string; unit: string; ref: number; isLimit?: boolean }[] = [
  { key: "energy", label: "Calories", unit: "kcal", ref: 2000 },
  { key: "protein", label: "Protein", unit: "g", ref: 50 },
  { key: "total_fat", label: "Total fat", unit: "g", ref: 67, isLimit: true },
  { key: "added_sugars", label: "Added sugars", unit: "g", ref: 50, isLimit: true },
  { key: "sodium", label: "Sodium", unit: "mg", ref: 2000, isLimit: true },
  { key: "dietary_fibre", label: "Dietary fibre", unit: "g", ref: 25 },
];

export function PortionCalculator({ report }: PortionCalculatorProps) {
  const serving = report.extracted_label.serving_info;
  const servingAmt = serving.serving_size_amount;
  const netAmt = serving.net_quantity_amount;
  const unit = serving.serving_size_unit || serving.net_quantity_unit || "g";

  const hasServing = Object.values(report.per_serving_nutrients).some((v) => v !== null);
  const hasPer100 = Object.values(report.per_100_nutrients).some((v) => v !== null);
  const hasPacket = Object.values(report.per_packet_nutrients).some((v) => v !== null);

  const [mode, setMode] = useState<PresetMode>(hasServing ? "one" : hasPacket ? "packet" : "custom");
  const [customGrams, setCustomGrams] = useState<string>(servingAmt ? String(servingAmt) : "100");

  const calculated = useMemo(() => {
    const out: Record<string, number | null> = {};
    const parsedCustom = parseFloat(customGrams);

    for (const item of DISPLAY_KEYS) {
      if (mode === "half" && hasServing) {
        const v = report.per_serving_nutrients[item.key];
        out[item.key] = v != null ? v * 0.5 : null;
      } else if (mode === "one" && hasServing) {
        out[item.key] = report.per_serving_nutrients[item.key] ?? null;
      } else if (mode === "two" && hasServing) {
        const v = report.per_serving_nutrients[item.key];
        out[item.key] = v != null ? v * 2 : null;
      } else if (mode === "packet" && hasPacket) {
        out[item.key] = report.per_packet_nutrients[item.key] ?? null;
      } else if (mode === "custom" && hasPer100 && Number.isFinite(parsedCustom) && parsedCustom >= 0) {
        const v = report.per_100_nutrients[item.key];
        out[item.key] = v != null ? (v * parsedCustom) / 100 : null;
      } else {
        out[item.key] = null;
      }
    }
    return out;
  }, [mode, customGrams, hasServing, hasPacket, hasPer100, report]);

  const portionWarnings = useMemo(() => {
    const warnings: string[] = [];
    for (const item of DISPLAY_KEYS) {
      const val = calculated[item.key];
      if (val != null && item.isLimit) {
        const pct = (val / item.ref) * 100;
        if (pct >= 30) {
          warnings.push(
            `This portion supplies ${pct.toFixed(0)}% of your daily maximum ${item.label.toLowerCase()} guideline.`,
          );
        }
      }
    }
    return warnings;
  }, [calculated]);

  const presets: { id: PresetMode; label: string; disabled: boolean }[] = [
    { id: "half", label: "½ serving", disabled: !hasServing },
    { id: "one", label: "1 serving", disabled: !hasServing },
    { id: "two", label: "2 servings", disabled: !hasServing },
    { id: "packet", label: "Entire packet", disabled: !hasPacket },
    { id: "custom", label: `Custom (${unit})`, disabled: !hasPer100 },
  ];

  return (
    <section className="rounded-2xl border border-[#E7E5DE] bg-white p-6 shadow-sm">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="flex items-center gap-2 text-lg font-semibold text-[#18221B]">
            <Calculator className="h-5 w-5 text-[#1B4332]" />
            Interactive Portion Calculator
          </h2>
          <p className="mt-1 text-sm text-[#5C665E]">
            Updates locally in your browser without extra AI calls.
            {servingAmt && ` Declared serving: ${servingAmt} ${unit}.`}
            {netAmt && ` Whole pack: ${netAmt} ${unit}.`}
          </p>
        </div>
      </div>

      <div className="mt-4 flex flex-wrap gap-2">
        {presets.map((p) => (
          <button
            key={p.id}
            type="button"
            disabled={p.disabled}
            onClick={() => setMode(p.id)}
            className={cn(
              "rounded-xl px-3.5 py-2 text-sm font-medium transition-colors",
              mode === p.id
                ? "bg-[#1B4332] text-white"
                : "border border-[#E2DFD6] bg-[#FAF8F4] text-[#2F3A32] hover:bg-[#EFECE4]",
              p.disabled && "cursor-not-allowed opacity-40 hover:bg-[#FAF8F4]",
            )}
          >
            {p.label}
          </button>
        ))}
      </div>

      {mode === "custom" && hasPer100 && (
        <div className="mt-4 flex items-center gap-3">
          <label htmlFor="custom-portion-input" className="text-sm font-medium text-[#3D4740]">
            Amount ({unit}):
          </label>
          <input
            id="custom-portion-input"
            type="number"
            min={0}
            max={5000}
            step="1"
            value={customGrams}
            onChange={(e) => setCustomGrams(e.target.value)}
            className="w-28 rounded-xl border border-[#D4D1C7] bg-white px-3 py-1.5 text-sm font-medium text-[#18221B] focus:border-[#1B4332] focus:outline-none focus:ring-2 focus:ring-[#1B4332]/20"
          />
        </div>
      )}

      <div className="mt-5 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
        {DISPLAY_KEYS.map((item) => {
          const val = calculated[item.key];
          const pct = val != null ? (val / item.ref) * 100 : null;
          return (
            <div key={item.key} className="rounded-xl border border-[#ECEAE3] bg-[#FAF8F4] p-3.5">
              <p className="text-xs font-medium text-[#5C665E]">{item.label}</p>
              <p className="mt-1 text-lg font-bold text-[#18221B]">
                {formatAmount(val, item.unit)}
              </p>
              <p className="mt-0.5 text-xs text-[#6B7280]">
                {pct != null ? `${pct.toFixed(0)}% daily ref` : "—"}
              </p>
            </div>
          );
        })}
      </div>

      {portionWarnings.length > 0 && (
        <div className="mt-4 space-y-1.5 rounded-xl border border-[#FDE68A] bg-[#FEF3C7]/60 p-3.5 text-xs text-[#92400E]">
          {portionWarnings.map((w, idx) => (
            <p key={idx} className="flex items-start gap-2">
              <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
              <span>{w}</span>
            </p>
          ))}
        </div>
      )}
    </section>
  );
}
