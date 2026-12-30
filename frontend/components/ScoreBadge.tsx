"use client";

import { useState } from "react";
import { ChevronDown, ChevronUp, ExternalLink, Info } from "lucide-react";
import type { NutritionScore } from "@/types/nutrition";
import { cn, getEstimateGrade, getNutriScoreColor } from "@/lib/utils";

interface ScoreBadgeProps {
  score: NutritionScore;
}

const GRADES: Array<"A" | "B" | "C" | "D" | "E"> = ["A", "B", "C", "D", "E"];

export function ScoreBadge({ score }: ScoreBadgeProps) {
  const [showMethodology, setShowMethodology] = useState(false);
  const grade = getEstimateGrade(score);
  const colors = getNutriScoreColor(grade);
  const displayVal = score.display_score_0_100 ?? 0;
  const radius = 44;
  const circumference = 2 * Math.PI * radius;
  const dashOffset = circumference - (displayVal / 100) * circumference;

  return (
    <section className="rounded-2xl border border-[#E7E5DE] bg-white p-6 shadow-sm">
      <div className="flex flex-col gap-6 sm:flex-row sm:items-center">
        {/* Circular indicator */}
        <div className="flex shrink-0 items-center justify-center">
          <div className="relative h-28 w-28">
            <svg className="h-28 w-28 -rotate-90" viewBox="0 0 100 100" aria-hidden="true">
              <circle
                cx="50"
                cy="50"
                r={radius}
                fill="none"
                stroke="#EAE8E0"
                strokeWidth="8"
              />
              {score.is_available && (
                <circle
                  cx="50"
                  cy="50"
                  r={radius}
                  fill="none"
                  stroke={colors.ring}
                  strokeWidth="8"
                  strokeLinecap="round"
                  strokeDasharray={circumference}
                  strokeDashoffset={dashOffset}
                  className="transition-all duration-700"
                />
              )}
            </svg>
            <div className="absolute inset-0 flex flex-col items-center justify-center">
              {score.is_available && grade ? (
                <>
                  <span className="text-3xl font-bold leading-none text-[#1B4332]">
                    {grade}
                  </span>
                  <span className="mt-1 text-[11px] font-medium text-[#5C665E]">
                    {displayVal}/100 view
                  </span>
                </>
              ) : (
                <span className="text-xs font-medium text-[#6B7280] text-center px-2">
                  Score unavailable
                </span>
              )}
            </div>
          </div>
        </div>

        {/* Summary & Grade strip */}
        <div className="min-w-0 flex-1 space-y-3">
          <div className="flex flex-wrap items-center gap-2">
            <h2 className="text-lg font-semibold text-[#18221B]">Nutrition Estimate</h2>
            <span className="rounded-full bg-[#EFECE4] px-2.5 py-0.5 text-xs font-medium text-[#4B554E]">
              {score.methodology_name} • {score.product_category_used}
            </span>
          </div>

          {score.is_available ? (
            <div className="flex items-center gap-1.5" aria-label="Approximate LabelLens estimate scale A through E">
              {GRADES.map((g) => {
                const isActive = g === grade;
                const gc = getNutriScoreColor(g);
                return (
                  <span
                    key={g}
                    className={cn(
                      "flex h-8 w-8 items-center justify-center rounded-lg text-sm font-bold transition-all",
                      isActive
                        ? cn(gc.bg, gc.text, "scale-110 shadow-sm ring-2 ring-offset-2 ring-[#1B4332]/20")
                        : "bg-[#F3F2EC] text-[#8A918B]",
                    )}
                  >
                    {g}
                  </span>
                );
              })}
              <span className="ml-2 text-xs text-[#5C665E]">
                Per 100{score.basis_used === "per_100ml" ? " ml" : " g"} (independent of portion size)
              </span>
            </div>
          ) : (
            <div className="rounded-xl border border-[#FDE68A] bg-[#FEF3C7]/60 px-3.5 py-2.5 text-sm text-[#92400E]">
              {score.unavailable_reason}
            </div>
          )}

          <p className="text-sm leading-relaxed text-[#3D4740]">{score.summary}</p>
        </div>
      </div>

      {/* Factors */}
      {score.is_available && (
        <div className="mt-6 grid gap-4 sm:grid-cols-2">
          <div className="rounded-xl border border-[#D8F3DC] bg-[#F2FAF4] p-4">
            <h3 className="text-xs font-semibold uppercase tracking-wide text-[#1B4332]">
              Positive contributing factors
            </h3>
            <ul className="mt-2.5 space-y-2 text-sm text-[#26402F]">
              {score.positive_factors.map((f) => (
                <li key={f.nutrient} className="flex items-start justify-between gap-2">
                  <div>
                    <span className="font-medium">{f.nutrient}</span>
                    <span className="block text-xs text-[#4B6353]">{f.value_description}</span>
                  </div>
                  <span className="shrink-0 rounded-md bg-[#D8F3DC] px-2 py-0.5 text-xs font-semibold text-[#1B4332]">
                    −{f.points} pts
                  </span>
                </li>
              ))}
            </ul>
          </div>

          <div className="rounded-xl border border-[#FDE68A] bg-[#FFFBEB] p-4">
            <h3 className="text-xs font-semibold uppercase tracking-wide text-[#92400E]">
              Negative contributing factors
            </h3>
            <ul className="mt-2.5 space-y-2 text-sm text-[#573A0E]">
              {score.negative_factors.map((f) => (
                <li key={f.nutrient} className="flex items-start justify-between gap-2">
                  <div>
                    <span className="font-medium">{f.nutrient}</span>
                    <span className="block text-xs text-[#7C5A22]">{f.value_description}</span>
                  </div>
                  <span className="shrink-0 rounded-md bg-[#FEF3C7] px-2 py-0.5 text-xs font-semibold text-[#92400E]">
                    +{f.points} pts
                  </span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      )}

      {/* Expandable methodology */}
      <div className="mt-5 border-t border-[#ECEAE3] pt-4">
        <button
          type="button"
          onClick={() => setShowMethodology((v) => !v)}
          className="inline-flex items-center gap-1.5 text-sm font-medium text-[#1B4332] hover:underline"
        >
          <Info className="h-4 w-4" />
          Calculation methodology & limitations
          {showMethodology ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
        </button>

        {showMethodology && (
          <div className="mt-3 space-y-3 rounded-xl bg-[#FAF8F4] p-4 text-xs leading-relaxed text-[#434D46]">
            <div>
              <p className="font-semibold text-[#18221B]">
                {score.methodology_name} — {score.methodology_version}
              </p>
              <a
                href={score.methodology_source_url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1 text-[#1B4332] underline"
              >
                Nutri-Score background reference, not model validation <ExternalLink className="h-3 w-3" />
              </a>
            </div>

            {score.calculation_breakdown.length > 0 && (
              <ul className="list-disc space-y-1 pl-4">
                {score.calculation_breakdown.map((line, i) => (
                  <li key={i}>{line}</li>
                ))}
              </ul>
            )}

            {score.limitations.length > 0 && (
              <div>
                <p className="font-semibold text-[#18221B]">Limitations</p>
                <ul className="mt-1 list-disc space-y-1 pl-4">
                  {score.limitations.map((lim, i) => (
                    <li key={i}>{lim}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}
      </div>
    </section>
  );
}
