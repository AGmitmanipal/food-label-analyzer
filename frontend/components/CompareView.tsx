"use client";

import { useState } from "react";
import { ArrowLeft, GitCompareArrows } from "lucide-react";
import type { SavedReport } from "@/types/nutrition";
import { cn, formatAmount, getEstimateGrade, getNutriScoreColor } from "@/lib/utils";

interface CompareViewProps {
  reports: SavedReport[];
  onBack: () => void;
}

type Preference = "higher_protein" | "lower_added_sugar" | "higher_fibre" | "lower_sodium";

const ROWS: { key: string; label: string; unit: string; better: "high" | "low" }[] = [
  { key: "energy", label: "Energy", unit: "kcal", better: "low" },
  { key: "added_sugars", label: "Added sugars", unit: "g", better: "low" },
  { key: "protein", label: "Protein", unit: "g", better: "high" },
  { key: "dietary_fibre", label: "Dietary fibre", unit: "g", better: "high" },
  { key: "saturated_fat", label: "Saturated fat", unit: "g", better: "low" },
  { key: "sodium", label: "Sodium", unit: "mg", better: "low" },
];

export function CompareView({ reports, onBack }: CompareViewProps) {
  const [leftId, setLeftId] = useState(reports[0]?.id || "");
  const [rightId, setRightId] = useState(reports[1]?.id || reports[0]?.id || "");
  const [preference, setPreference] = useState<Preference>("lower_added_sugar");

  const left = reports.find((r) => r.id === leftId);
  const right = reports.find((r) => r.id === rightId);

  const prefConfig: Record<Preference, { key: string; label: string; higherIsBetter: boolean }> = {
    higher_protein: { key: "protein", label: "Higher protein", higherIsBetter: true },
    lower_added_sugar: { key: "added_sugars", label: "Lower added sugar", higherIsBetter: false },
    higher_fibre: { key: "dietary_fibre", label: "Higher fibre", higherIsBetter: true },
    lower_sodium: { key: "sodium", label: "Lower sodium", higherIsBetter: false },
  };

  let prefSummary = "Select two different saved products to compare per 100 g/ml.";
  if (left && right && left.id !== right.id) {
    const cfg = prefConfig[preference];
    const lv = left.report.per_100_nutrients[cfg.key];
    const rv = right.report.per_100_nutrients[cfg.key];
    if (lv == null || rv == null) {
      prefSummary = `Insufficient per-100 data for ${cfg.label.toLowerCase()} comparison.`;
    } else if (Math.abs(lv - rv) < 0.05) {
      prefSummary = `Both products have essentially the same amount for ${cfg.label.toLowerCase()}.`;
    } else {
      const leftWins = cfg.higherIsBetter ? lv > rv : lv < rv;
      const winner = leftWins ? left.report.product_name : right.report.product_name;
      prefSummary = `${winner || "Product"} better matches "${cfg.label}" (${lv} vs ${rv} per 100 g/ml).`;
    }
  }

  return (
    <div className="space-y-6">
      <button
        type="button"
        onClick={onBack}
        className="inline-flex items-center gap-1.5 text-sm font-medium text-[#4B554E] hover:text-[#1B4332]"
      >
        <ArrowLeft className="h-4 w-4" />
        Back
      </button>

      <div className="rounded-2xl border border-[#E7E5DE] bg-white p-6 shadow-sm">
        <h1 className="flex items-center gap-2 text-2xl font-bold text-[#18221B]">
          <GitCompareArrows className="h-6 w-6 text-[#1B4332]" />
          Compare Products
        </h1>
        <p className="mt-1 text-sm text-[#5C665E]">
          Compared on a compatible per-100 g/ml basis. Avoid treating products from very different
          categories as directly interchangeable.
        </p>

        {reports.length < 2 ? (
          <div className="mt-6 rounded-xl border border-[#FDE68A] bg-[#FEF3C7]/60 p-4 text-sm text-[#92400E]">
            Save at least two food label reports to your device history to compare them side by side.
          </div>
        ) : (
          <>
            <div className="mt-5 grid gap-4 sm:grid-cols-2">
              <div>
                <label className="text-xs font-medium text-[#5C665E]">Product A</label>
                <select
                  value={leftId}
                  onChange={(e) => setLeftId(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-[#D4D1C7] bg-[#FAF8F4] px-3 py-2 text-sm text-[#18221B]"
                >
                  {reports.map((r) => (
                    <option key={r.id} value={r.id}>
                      {r.report.product_name || "Unnamed product"}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="text-xs font-medium text-[#5C665E]">Product B</label>
                <select
                  value={rightId}
                  onChange={(e) => setRightId(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-[#D4D1C7] bg-[#FAF8F4] px-3 py-2 text-sm text-[#18221B]"
                >
                  {reports.map((r) => (
                    <option key={r.id} value={r.id}>
                      {r.report.product_name || "Unnamed product"}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div className="mt-4 flex flex-wrap gap-2">
              {(Object.keys(prefConfig) as Preference[]).map((p) => (
                <button
                  key={p}
                  type="button"
                  onClick={() => setPreference(p)}
                  className={cn(
                    "rounded-lg px-3 py-1.5 text-xs font-medium transition-colors",
                    preference === p
                      ? "bg-[#1B4332] text-white"
                      : "bg-[#F3F2EC] text-[#4B554E] hover:bg-[#E7E5DE]",
                  )}
                >
                  {prefConfig[p].label}
                </button>
              ))}
            </div>

            <div className="mt-4 rounded-xl border border-[#D8F3DC] bg-[#F2FAF4] px-4 py-3 text-sm font-medium text-[#1B4332]">
              {prefSummary}
            </div>

            {left && right && (
              <div className="mt-6 overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead>
                    <tr className="border-b border-[#E7E5DE] text-xs uppercase tracking-wide text-[#5C665E]">
                      <th className="py-2.5 pr-4">Nutrient (per 100 g/ml)</th>
                      <th className="py-2.5 px-4">{left.report.product_name || "Product A"}</th>
                      <th className="py-2.5 pl-4">{right.report.product_name || "Product B"}</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#ECEAE3]">
                    <tr>
                      <td className="py-3 pr-4 font-medium text-[#18221B]">LabelLens estimate</td>
                      {[left, right].map((item) => {
                        const g = getEstimateGrade(item.report.nutrition_score);
                        const c = getNutriScoreColor(g);
                        return (
                          <td key={item.id} className="py-3 px-4">
                            {g ? (
                              <span
                                className={cn(
                                  "inline-flex h-7 w-7 items-center justify-center rounded-md text-xs font-bold",
                                  c.bg,
                                  c.text,
                                )}
                              >
                                {g}
                              </span>
                            ) : (
                              "—"
                            )}
                          </td>
                        );
                      })}
                    </tr>
                    {ROWS.map((row) => {
                      const lv = left.report.per_100_nutrients[row.key];
                      const rv = right.report.per_100_nutrients[row.key];
                      return (
                        <tr key={row.key}>
                          <td className="py-3 pr-4 font-medium text-[#3D4740]">{row.label}</td>
                          <td className="py-3 px-4 text-[#18221B]">
                            {formatAmount(lv, row.unit)}
                          </td>
                          <td className="py-3 pl-4 text-[#18221B]">
                            {formatAmount(rv, row.unit)}
                          </td>
                        </tr>
                      );
                    })}
                    <tr>
                      <td className="py-3 pr-4 font-medium text-[#3D4740]">Ingredients count</td>
                      <td className="py-3 px-4 text-[#18221B]">
                        {left.report.ingredient_assessments.length}
                      </td>
                      <td className="py-3 pl-4 text-[#18221B]">
                        {right.report.ingredient_assessments.length}
                      </td>
                    </tr>
                  </tbody>
                </table>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}
