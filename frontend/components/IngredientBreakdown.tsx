"use client";

import { useMemo, useState } from "react";
import { Search, ChevronDown, ChevronUp, AlertCircle, ShieldAlert } from "lucide-react";
import type { IngredientAssessment, IngredientCategoryLevel } from "@/types/nutrition";
import { cn, getIngredientBadgeClasses } from "@/lib/utils";

interface IngredientBreakdownProps {
  ingredients: IngredientAssessment[];
  declaredAllergens: string[];
  mayContainAllergens: string[];
  rawText?: string | null;
}

const FILTERS: { id: "all" | IngredientCategoryLevel; label: string }[] = [
  { id: "all", label: "All" },
  { id: "generally_beneficial", label: "Beneficial" },
  { id: "neutral_or_functional", label: "Neutral / Functional" },
  { id: "consider_limiting", label: "Consider limiting" },
  { id: "allergen_awareness", label: "Allergens" },
];

export function IngredientBreakdown({
  ingredients,
  declaredAllergens,
  mayContainAllergens,
  rawText,
}: IngredientBreakdownProps) {
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState<"all" | IngredientCategoryLevel>("all");
  const [expanded, setExpanded] = useState<string | null>(null);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return ingredients.filter((ing) => {
      if (filter !== "all" && ing.assessment_category !== filter) return false;
      if (!q) return true;
      return (
        ing.name.toLowerCase().includes(q) ||
        ing.common_name.toLowerCase().includes(q) ||
        (ing.ins_or_e_code || "").toLowerCase().includes(q)
      );
    });
  }, [ingredients, query, filter]);

  return (
    <section className="rounded-2xl border border-[#E7E5DE] bg-white p-6 shadow-sm">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold text-[#18221B]">Ingredient Breakdown</h2>
          <p className="mt-0.5 text-xs text-[#5C665E]">
            {ingredients.length} ingredient{ingredients.length === 1 ? "" : "s"} identified.
            Additives are not automatically treated as harmful; exact quantities are noted only when declared.
          </p>
        </div>
      </div>

      {/* Allergen banners */}
      {(declaredAllergens.length > 0 || mayContainAllergens.length > 0) && (
        <div className="mt-4 flex flex-wrap gap-2 rounded-xl border border-[#FECACA] bg-[#FEF2F2] p-3.5 text-xs text-[#991B1B]">
          <ShieldAlert className="h-4 w-4 shrink-0" />
          <div className="space-y-0.5">
            {declaredAllergens.length > 0 && (
              <p>
                <span className="font-semibold">Declared allergens:</span>{" "}
                {declaredAllergens.join(", ")}
              </p>
            )}
            {mayContainAllergens.length > 0 && (
              <p>
                <span className="font-semibold">May contain:</span>{" "}
                {mayContainAllergens.join(", ")}
              </p>
            )}
          </div>
        </div>
      )}

      {/* Search & filters */}
      {ingredients.length > 0 ? (
        <>
          <div className="mt-4 flex flex-col gap-3 sm:flex-row sm:items-center">
            <div className="relative flex-1">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#6B7280]" />
              <input
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search ingredients or INS/E-numbers…"
                className="w-full rounded-xl border border-[#D4D1C7] bg-[#FAF8F4] py-2 pl-9 pr-3 text-sm text-[#18221B] placeholder:text-[#7D857E] focus:border-[#1B4332] focus:bg-white focus:outline-none focus:ring-2 focus:ring-[#1B4332]/15"
              />
            </div>
            <div className="flex flex-wrap gap-1.5">
              {FILTERS.map((f) => (
                <button
                  key={f.id}
                  type="button"
                  onClick={() => setFilter(f.id)}
                  className={cn(
                    "rounded-lg px-2.5 py-1.5 text-xs font-medium transition-colors",
                    filter === f.id
                      ? "bg-[#1B4332] text-white"
                      : "bg-[#F3F2EC] text-[#4B554E] hover:bg-[#E7E5DE]",
                  )}
                >
                  {f.label}
                </button>
              ))}
            </div>
          </div>

          <div className="mt-4 space-y-2.5">
            {filtered.map((ing, idx) => {
              const key = `${ing.name}-${idx}`;
              const isOpen = expanded === key;
              return (
                <div
                  key={key}
                  className="overflow-hidden rounded-xl border border-[#ECEAE3] bg-[#FAF8F4]"
                >
                  <button
                    type="button"
                    onClick={() => setExpanded(isOpen ? null : key)}
                    className="flex w-full items-center justify-between gap-3 px-4 py-3 text-left hover:bg-[#F3F1EA]"
                  >
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="text-sm font-semibold text-[#18221B]">{ing.name}</span>
                        {ing.ins_or_e_code && (
                          <span className="rounded bg-[#E7E5DE] px-1.5 py-0.5 text-[11px] font-medium text-[#3D4740]">
                            {ing.ins_or_e_code}
                          </span>
                        )}
                        <span
                          className={cn(
                            "rounded-full border px-2 py-0.5 text-[11px] font-medium",
                            getIngredientBadgeClasses(ing.assessment_category),
                          )}
                        >
                          {ing.assessment_label}
                        </span>
                      </div>
                      <p className="mt-0.5 truncate text-xs text-[#5C665E]">
                        {ing.purpose_in_product}
                      </p>
                    </div>
                    <span className="shrink-0 text-[#6B7280]">
                      {isOpen ? (
                        <ChevronUp className="h-4 w-4" />
                      ) : (
                        <ChevronDown className="h-4 w-4" />
                      )}
                    </span>
                  </button>

                  {isOpen && (
                    <div className="space-y-2 border-t border-[#E7E5DE] bg-white px-4 py-3 text-xs leading-relaxed text-[#3D4740]">
                      <div className="grid gap-2.5 sm:grid-cols-2">
                        <p>
                          <span className="font-semibold text-[#18221B]">Common name:</span>{" "}
                          {ing.common_name} ({ing.ingredient_category})
                        </p>
                        <p>
                          <span className="font-semibold text-[#18221B]">Nutrition role:</span>{" "}
                          {ing.nutritional_contribution}
                        </p>
                      </div>
                      <p>
                        <span className="font-semibold text-[#18221B]">Plain-language note:</span>{" "}
                        {ing.plain_language_explanation}
                      </p>
                      {ing.potential_concerns && (
                        <p className="text-[#92400E]">
                          <span className="font-semibold">Potential considerations:</span>{" "}
                          {ing.potential_concerns}
                        </p>
                      )}
                      {ing.allergen_info && (
                        <p className="text-[#991B1B]">
                          <span className="font-semibold">Allergen note:</span> {ing.allergen_info}
                        </p>
                      )}
                      {ing.uncertainty_note && (
                        <p className="text-[#5C665E] italic">{ing.uncertainty_note}</p>
                      )}
                      {ing.evidence_source && (
                        <p className="text-[11px] text-[#6B7280]">
                          Evidence source: {ing.evidence_source}
                        </p>
                      )}
                    </div>
                  )}
                </div>
              );
            })}
            {filtered.length === 0 && (
              <p className="py-6 text-center text-sm text-[#6B7280]">
                No ingredients match your current search or filter.
              </p>
            )}
          </div>
        </>
      ) : (
        <div className="mt-4 flex items-center gap-2 rounded-xl border border-[#FDE68A] bg-[#FEF3C7]/50 p-4 text-sm text-[#92400E]">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>
            No ingredients list could be extracted. Try uploading a clearer photo of the
            ingredients panel.
          </span>
        </div>
      )}

      {rawText && (
        <div className="mt-4 rounded-xl bg-[#F5F3EC] p-3 text-xs text-[#5C665E]">
          <span className="font-semibold text-[#3D4740]">Raw text from label: </span>
          {rawText}
        </div>
      )}
    </section>
  );
}
