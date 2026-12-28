"use client";

import { useState } from "react";
import { ChevronDown, ChevronUp, AlertTriangle, ExternalLink } from "lucide-react";
import {
  Bar,
  BarChart,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { NutrientAssessment } from "@/types/nutrition";
import { cn, formatAmount, formatBasisLabel, getAssessmentBadgeClasses } from "@/lib/utils";

interface NutrientBreakdownProps {
  assessments: NutrientAssessment[];
  activeBasis: string;
}

const MACRO_KEYS = ["energy", "protein", "carbohydrates", "total_fat", "dietary_fibre"];

export function NutrientBreakdown({ assessments, activeBasis }: NutrientBreakdownProps) {
  const [expandedKey, setExpandedKey] = useState<string | null>("added_sugars");

  const macros = MACRO_KEYS.map((k) => assessments.find((a) => a.key === k)).filter(
    (x): x is NutrientAssessment => Boolean(x),
  );

  const chartData = assessments
    .filter((a) => a.daily_percentage != null && a.key !== "cholesterol")
    .map((a) => ({
      name: a.display_name.replace(" (Calories)", "").replace("Dietary ", ""),
      pct: Math.min(a.daily_percentage ?? 0, 120),
      actualPct: a.daily_percentage ?? 0,
      level: a.assessment_level,
    }));

  const barColor = (level: string) => {
    switch (level) {
      case "beneficial":
        return "#40916C";
      case "high":
        return "#DC2626";
      case "moderate":
        return "#D97706";
      default:
        return "#6B9080";
    }
  };

  return (
    <div className="space-y-6">
      {/* Macronutrient overview */}
      <section className="rounded-2xl border border-[#E7E5DE] bg-white p-6 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-lg font-semibold text-[#18221B]">Macronutrient Overview</h2>
          <span className="rounded-full bg-[#EFECE4] px-3 py-1 text-xs font-medium text-[#4B554E]">
            {formatBasisLabel(activeBasis)}
          </span>
        </div>

        <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
          {macros.map((m) => (
            <div key={m.key} className="rounded-xl border border-[#ECEAE3] bg-[#FAF8F4] p-4">
              <p className="text-xs font-medium text-[#5C665E]">
                {m.display_name.replace(" (Calories)", "")}
              </p>
              <p className="mt-1.5 text-2xl font-bold tracking-tight text-[#1B4332]">
                {formatAmount(m.amount, m.unit)}
              </p>
              <p className="mt-1 text-xs text-[#6B7280]">
                {m.daily_percentage != null ? `${m.daily_percentage}% of daily ref` : "Not declared"}
              </p>
            </div>
          ))}
        </div>

        {chartData.length > 0 && (
          <div className="mt-6">
            <p className="mb-2 text-xs font-medium text-[#5C665E]">
              % of daily reference value ({formatBasisLabel(activeBasis)})
            </p>
            <div className="h-56 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData} margin={{ top: 8, right: 8, left: -16, bottom: 24 }}>
                  <XAxis
                    dataKey="name"
                    tick={{ fontSize: 11, fill: "#5C665E" }}
                    angle={-25}
                    textAnchor="end"
                    interval={0}
                  />
                  <YAxis tick={{ fontSize: 11, fill: "#5C665E" }} unit="%" />
                  <Tooltip
                    formatter={(_v, _name, item) => [
                      `${item?.payload?.actualPct ?? 0}%`,
                      "Daily Reference",
                    ]}
                    contentStyle={{
                      borderRadius: "10px",
                      border: "1px solid #E7E5DE",
                      fontSize: "12px",
                    }}
                  />
                  <Bar dataKey="pct" radius={[6, 6, 0, 0]}>
                    {chartData.map((entry, idx) => (
                      <Cell key={idx} fill={barColor(entry.level)} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}
      </section>

      {/* Detailed expandable breakdown */}
      <section className="rounded-2xl border border-[#E7E5DE] bg-white p-6 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-lg font-semibold text-[#18221B]">Detailed Nutritional Breakdown</h2>
            <p className="mt-0.5 text-xs text-[#5C665E]">
              Click any nutrient to read what it does, its reference source, and portion notes.
            </p>
          </div>
        </div>

        <div className="mt-4 divide-y divide-[#ECEAE3]">
          {assessments.map((n) => {
            const isOpen = expandedKey === n.key;
            const barWidth = Math.min(Math.max(n.daily_percentage ?? 0, 0), 100);
            return (
              <div key={n.key} className="py-3">
                <button
                  type="button"
                  onClick={() => setExpandedKey(isOpen ? null : n.key)}
                  className="flex w-full items-center gap-3 text-left focus:outline-none focus-visible:ring-2 focus-visible:ring-[#1B4332] rounded-lg py-1"
                >
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-sm font-semibold text-[#18221B]">
                        {n.display_name}
                      </span>
                      <span
                        className={cn(
                          "rounded-full border px-2 py-0.5 text-[11px] font-medium",
                          getAssessmentBadgeClasses(n.assessment_level),
                        )}
                      >
                        {n.assessment_label}
                      </span>
                      {n.is_uncertain && (
                        <span className="inline-flex items-center gap-1 rounded-full bg-[#FEF3C7] px-2 py-0.5 text-[11px] font-medium text-[#92400E]">
                          <AlertTriangle className="h-3 w-3" /> Unclear
                        </span>
                      )}
                    </div>

                    <div className="mt-2 flex items-center gap-3">
                      <div className="h-2 flex-1 overflow-hidden rounded-full bg-[#F1EFE9]">
                        {n.daily_percentage != null && (
                          <div
                            className="h-full rounded-full transition-all"
                            style={{
                              width: `${barWidth}%`,
                              backgroundColor: barColor(n.assessment_level),
                            }}
                          />
                        )}
                      </div>
                      <span className="w-14 text-right text-xs font-medium text-[#4B554E]">
                        {n.daily_percentage != null ? `${n.daily_percentage}%` : "—"}
                      </span>
                    </div>
                  </div>

                  <div className="hidden w-36 text-right sm:block">
                    <p className="text-sm font-semibold text-[#18221B]">
                      {formatAmount(n.amount, n.unit)}
                    </p>
                    <p className="text-[11px] text-[#6B7280]">
                      Ref: {formatAmount(n.reference_amount, n.reference_unit, 0)}
                    </p>
                  </div>

                  <span className="text-[#6B7280]">
                    {isOpen ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
                  </span>
                </button>

                {isOpen && n.explanation && (
                  <div className="mt-3 space-y-2.5 rounded-xl bg-[#FAF8F4] p-4 text-xs leading-relaxed text-[#3D4740]">
                    <div className="grid gap-3 sm:grid-cols-2">
                      <div>
                        <p className="font-semibold text-[#18221B]">What is it?</p>
                        <p className="mt-0.5">{n.explanation.what_is_it}</p>
                      </div>
                      <div>
                        <p className="font-semibold text-[#18221B]">Why does it matter?</p>
                        <p className="mt-0.5">{n.explanation.why_it_matters}</p>
                      </div>
                      <div>
                        <p className="font-semibold text-[#18221B]">In this product</p>
                        <p className="mt-0.5">
                          {n.explanation.amount_in_product} {n.explanation.reference_context}
                        </p>
                      </div>
                      <div>
                        <p className="font-semibold text-[#18221B]">Balanced diet & portions</p>
                        <p className="mt-0.5">
                          {n.explanation.balanced_diet_context} {n.explanation.portion_scaling_note}
                        </p>
                      </div>
                    </div>

                    {n.warnings.length > 0 && (
                      <div className="rounded-lg border border-[#FDE68A] bg-[#FEF3C7]/70 p-2.5 text-[#92400E]">
                        {n.warnings.map((w, i) => (
                          <p key={i} className="flex items-center gap-1.5">
                            <AlertTriangle className="h-3.5 w-3.5 shrink-0" />
                            <span>{w}</span>
                          </p>
                        ))}
                      </div>
                    )}

                    {n.reference_info && (
                      <div className="flex flex-wrap items-center justify-between gap-2 border-t border-[#E7E5DE] pt-2 text-[11px] text-[#5C665E]">
                        <span>
                          Source: {n.reference_info.source_organization} —{" "}
                          {n.reference_info.source_publication}
                        </span>
                        <a
                          href={n.reference_info.source_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex items-center gap-1 font-medium text-[#1B4332] hover:underline"
                        >
                          Reference <ExternalLink className="h-3 w-3" />
                        </a>
                      </div>
                    )}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </section>
    </div>
  );
}
