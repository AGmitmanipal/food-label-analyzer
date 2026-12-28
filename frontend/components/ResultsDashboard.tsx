"use client";

import { useState } from "react";
import {
  ArrowLeft,
  Bookmark,
  Check,
  Download,
  Edit3,
  GitCompareArrows,
  CheckCircle2,
  AlertTriangle,
  HelpCircle,
  Sparkles,
} from "lucide-react";
import type { AnalysisResponse, NutritionLabel } from "@/types/nutrition";
import { ScoreBadge } from "@/components/ScoreBadge";
import { NutrientBreakdown } from "@/components/NutrientBreakdown";
import { IngredientBreakdown } from "@/components/IngredientBreakdown";
import { PortionCalculator } from "@/components/PortionCalculator";
import { LabelEditorModal } from "@/components/LabelEditorModal";
import { downloadReportPdf } from "@/lib/pdf-export";
import { formatAmount, formatBasisLabel } from "@/lib/utils";

interface ResultsDashboardProps {
  report: AnalysisResponse;
  previewUrl?: string | null;
  isSample?: boolean;
  onScanAnother: () => void;
  onSaveReport: () => void;
  onCompare: () => void;
  onRecalculate: (label: NutritionLabel) => Promise<void>;
  isSaved: boolean;
}

export function ResultsDashboard({
  report,
  previewUrl,
  isSample,
  onScanAnother,
  onSaveReport,
  onCompare,
  onRecalculate,
  isSaved,
}: ResultsDashboardProps) {
  const [showEditor, setShowEditor] = useState(false);
  const serving = report.extracted_label.serving_info;
  const g = report.consumption_guidance;

  const suitabilityStyle: Record<string, string> = {
    regular: "bg-[#D8F3DC] text-[#1B4332]",
    moderate: "bg-[#FEF3C7] text-[#92400E]",
    occasional: "bg-[#FEE2E2] text-[#991B1B]",
    insufficient_data: "bg-[#F3F4F6] text-[#4B5563]",
  };

  return (
    <div className="space-y-6">
      {/* Action toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <button
          type="button"
          onClick={onScanAnother}
          className="inline-flex items-center gap-1.5 text-sm font-medium text-[#4B554E] hover:text-[#1B4332]"
        >
          <ArrowLeft className="h-4 w-4" />
          Scan another product
        </button>

        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={onSaveReport}
            disabled={isSaved}
            className="inline-flex items-center gap-1.5 rounded-xl border border-[#D4D1C7] bg-white px-3.5 py-2 text-sm font-medium text-[#18221B] hover:bg-[#FAF8F4] disabled:bg-[#E9F2EC] disabled:text-[#1B4332]"
          >
            {isSaved ? <Check className="h-4 w-4" /> : <Bookmark className="h-4 w-4" />}
            {isSaved ? "Saved locally" : "Save report"}
          </button>
          <button
            type="button"
            onClick={() => downloadReportPdf(report)}
            className="inline-flex items-center gap-1.5 rounded-xl border border-[#D4D1C7] bg-white px-3.5 py-2 text-sm font-medium text-[#18221B] hover:bg-[#FAF8F4]"
          >
            <Download className="h-4 w-4" />
            Download PDF
          </button>
          <button
            type="button"
            onClick={onCompare}
            className="inline-flex items-center gap-1.5 rounded-xl bg-[#1B4332] px-3.5 py-2 text-sm font-medium text-white hover:bg-[#143326]"
          >
            <GitCompareArrows className="h-4 w-4" />
            Compare
          </button>
        </div>
      </div>

      {/* Demo banner if sample */}
      {isSample && (
        <div className="flex items-center gap-2 rounded-xl border border-[#B7E4C7] bg-[#E9F2EC] px-4 py-2.5 text-xs font-medium text-[#1B4332]">
          <Sparkles className="h-4 w-4 shrink-0" />
          You are viewing a sample demonstration report. Upload your own food label on the home page for live Claude Vision analysis.
        </div>
      )}

      {/* 1. Product Overview */}
      <section className="rounded-2xl border border-[#E7E5DE] bg-white p-6 shadow-sm">
        <div className="flex flex-col gap-5 sm:flex-row sm:items-center">
          {previewUrl && (
            <img
              src={previewUrl}
              alt="Scanned food label"
              className="h-24 w-24 shrink-0 rounded-xl border border-[#E7E5DE] bg-[#FAF8F4] object-contain p-1"
            />
          )}
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-2">
              <span
                className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${suitabilityStyle[g.consumption_suitability]}`}
              >
                {g.suitability_label}
              </span>
              <span className="rounded-full bg-[#F3F2EC] px-2.5 py-0.5 text-xs font-medium text-[#5C665E]">
                Confidence: {report.extracted_label.extraction_confidence}
              </span>
            </div>
            <h1 className="mt-2 text-2xl font-bold tracking-tight text-[#18221B]">
              {report.product_name || "Unlabeled Food Product"}
            </h1>
            <p className="mt-1 text-sm text-[#5C665E]">
              {[
                report.brand,
                report.product_category,
                serving.serving_size_amount
                  ? `Serving: ${formatAmount(serving.serving_size_amount, serving.serving_size_unit)}`
                  : null,
                serving.net_quantity_amount
                  ? `Pack: ${formatAmount(serving.net_quantity_amount, serving.net_quantity_unit)}`
                  : null,
              ]
                .filter(Boolean)
                .join("  •  ") || `Basis: ${formatBasisLabel(report.active_basis)}`}
            </p>
          </div>
          <button
            type="button"
            onClick={() => setShowEditor(true)}
            className="inline-flex shrink-0 items-center gap-1.5 rounded-xl border border-[#D4D1C7] bg-[#FAF8F4] px-3.5 py-2 text-xs font-medium text-[#2F3A32] hover:bg-[#EFECE4]"
          >
            <Edit3 className="h-3.5 w-3.5" />
            Edit extracted values
          </button>
        </div>
      </section>

      {/* 2. Nutrition Score */}
      <ScoreBadge score={report.nutrition_score} />

      {/* 3. Key Insights */}
      <section className="grid gap-4 md:grid-cols-3">
        <div className="rounded-2xl border border-[#D8F3DC] bg-[#F2FAF4] p-5">
          <h3 className="flex items-center gap-1.5 text-sm font-semibold text-[#1B4332]">
            <CheckCircle2 className="h-4 w-4" /> Nutritional strengths
          </h3>
          <ul className="mt-2.5 space-y-1.5 text-xs leading-relaxed text-[#26402F]">
            {g.nutritional_strengths.length > 0 ? (
              g.nutritional_strengths.map((item, i) => <li key={i}>• {item}</li>)
            ) : (
              <li>No major strengths flagged from available values.</li>
            )}
          </ul>
        </div>

        <div className="rounded-2xl border border-[#FDE68A] bg-[#FFFBEB] p-5">
          <h3 className="flex items-center gap-1.5 text-sm font-semibold text-[#92400E]">
            <AlertTriangle className="h-4 w-4" /> Nutrients to watch
          </h3>
          <ul className="mt-2.5 space-y-1.5 text-xs leading-relaxed text-[#573A0E]">
            {g.nutrients_to_watch.length > 0 ? (
              g.nutrients_to_watch.map((item, i) => <li key={i}>• {item}</li>)
            ) : (
              <li>No high-limit nutrients flagged for the active basis.</li>
            )}
          </ul>
        </div>

        <div className="rounded-2xl border border-[#E7E5DE] bg-white p-5">
          <h3 className="flex items-center gap-1.5 text-sm font-semibold text-[#3D4740]">
            <HelpCircle className="h-4 w-4" /> Missing / unclear info
          </h3>
          <ul className="mt-2.5 space-y-1.5 text-xs leading-relaxed text-[#5C665E]">
            {report.missing_information.length > 0 ? (
              <li>Missing: {report.missing_information.join(", ")}</li>
            ) : (
              <li>All core fields extracted.</li>
            )}
            {report.uncertain_information.map((u, i) => (
              <li key={i} className="text-[#92400E]">• {u}</li>
            ))}
          </ul>
        </div>
      </section>

      {/* 4 & 5. Macronutrient Overview + Detailed Breakdown */}
      <NutrientBreakdown
        assessments={report.nutrient_assessments}
        activeBasis={report.active_basis}
      />

      {/* 6. Interactive Portion Calculator */}
      <PortionCalculator report={report} />

      {/* 7. Ingredient Breakdown */}
      <IngredientBreakdown
        ingredients={report.ingredient_assessments}
        declaredAllergens={report.extracted_label.declared_allergens}
        mayContainAllergens={report.extracted_label.may_contain_allergens}
        rawText={report.extracted_label.ingredients_raw_text}
      />

      {/* 8. Consumption Guidance */}
      <section className="rounded-2xl border border-[#E7E5DE] bg-white p-6 shadow-sm">
        <h2 className="text-lg font-semibold text-[#18221B]">Consumption Guidance</h2>
        <p className="mt-2 text-sm leading-relaxed text-[#3D4740]">{g.plain_language_summary}</p>

        <div className="mt-5 grid gap-4 sm:grid-cols-2">
          <div className="rounded-xl bg-[#FAF8F4] p-4">
            <h3 className="text-xs font-semibold uppercase tracking-wide text-[#4B554E]">
              Portion considerations
            </h3>
            <ul className="mt-2 space-y-1.5 text-xs text-[#3D4740]">
              {g.portion_considerations.map((p, i) => (
                <li key={i}>• {p}</li>
              ))}
            </ul>
          </div>
          <div className="rounded-xl bg-[#FAF8F4] p-4">
            <h3 className="text-xs font-semibold uppercase tracking-wide text-[#4B554E]">
              Suggested alternatives
            </h3>
            <ul className="mt-2 space-y-1.5 text-xs text-[#3D4740]">
              {g.suggested_alternatives.map((a, i) => (
                <li key={i}>• {a}</li>
              ))}
            </ul>
          </div>
        </div>

        {/* Consistency checks */}
        {report.consistency_checks.length > 0 && (
          <div className="mt-5 border-t border-[#ECEAE3] pt-4">
            <h3 className="text-xs font-semibold uppercase tracking-wide text-[#5C665E]">
              Mathematical consistency checks
            </h3>
            <ul className="mt-2 space-y-1 text-xs text-[#4B554E]">
              {report.consistency_checks.map((c, i) => (
                <li key={i} className="flex items-start gap-2">
                  <span className={c.passed ? "text-[#1B4332]" : "text-[#B45309]"}>
                    {c.passed ? "✓" : "!"}
                  </span>
                  <span>
                    <strong className="font-medium">{c.check_name}:</strong> {c.message}
                  </span>
                </li>
              ))}
            </ul>
          </div>
        )}

        <p className="mt-5 border-t border-[#ECEAE3] pt-3 text-[11px] leading-relaxed text-[#6B7280]">
          {g.disclaimer}
        </p>
      </section>

      {showEditor && (
        <LabelEditorModal
          label={report.extracted_label}
          onClose={() => setShowEditor(false)}
          onRecalculate={onRecalculate}
        />
      )}
    </div>
  );
}
