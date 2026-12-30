import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";
import type {
  AssessmentLevel,
  IngredientCategoryLevel,
  NutritionScore,
} from "@/types/nutrition";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatAmount(val: number | null | undefined, unit?: string | null, decimals = 1): string {
  if (val === null || val === undefined || Number.isNaN(val)) return "—";
  const rounded = Number(val.toFixed(decimals));
  const formatted = Number.isInteger(rounded) ? String(rounded) : String(rounded);
  return unit ? `${formatted} ${unit}` : formatted;
}

export function getAssessmentBadgeClasses(level: AssessmentLevel): string {
  switch (level) {
    case "beneficial":
      return "bg-[#D8F3DC] text-[#1B4332] border-[#B7E4C7]";
    case "high":
      return "bg-[#FEE2E2] text-[#991B1B] border-[#FECACA]";
    case "moderate":
      return "bg-[#FEF3C7] text-[#92400E] border-[#FDE68A]";
    case "low":
      return "bg-[#E6F4EA] text-[#1E5631] border-[#C8E6C9]";
    case "neutral":
      return "bg-[#F3F4F6] text-[#374151] border-[#E5E7EB]";
    default:
      return "bg-[#F5F5F0] text-[#6B7280] border-[#E5E5DC]";
  }
}

export function getIngredientBadgeClasses(category: IngredientCategoryLevel): string {
  switch (category) {
    case "generally_beneficial":
      return "bg-[#D8F3DC] text-[#1B4332] border-[#B7E4C7]";
    case "neutral_or_functional":
      return "bg-[#F3F4F6] text-[#374151] border-[#E5E7EB]";
    case "consider_limiting":
      return "bg-[#FEF3C7] text-[#92400E] border-[#FDE68A]";
    case "allergen_awareness":
      return "bg-[#FEE2E2] text-[#991B1B] border-[#FECACA]";
    default:
      return "bg-[#F5F5F0] text-[#6B7280] border-[#E5E5DC]";
  }
}

export function getNutriScoreColor(grade: string | null): { bg: string; text: string; ring: string } {
  switch (grade) {
    case "A":
      return { bg: "bg-[#1B4332]", text: "text-white", ring: "#1B4332" };
    case "B":
      return { bg: "bg-[#40916C]", text: "text-white", ring: "#40916C" };
    case "C":
      return { bg: "bg-[#D97706]", text: "text-white", ring: "#D97706" };
    case "D":
      return { bg: "bg-[#EA580C]", text: "text-white", ring: "#EA580C" };
    case "E":
      return { bg: "bg-[#B91C1C]", text: "text-white", ring: "#B91C1C" };
    default:
      return { bg: "bg-[#6B7280]", text: "text-white", ring: "#6B7280" };
  }
}

export function getEstimateGrade(score: NutritionScore): "A" | "B" | "C" | "D" | "E" | null {
  return score.estimate_grade ?? score.official_grade ?? null;
}

export function formatBasisLabel(basis: string): string {
  switch (basis) {
    case "per_serving":
      return "Per serving";
    case "per_100g":
      return "Per 100 g";
    case "per_100ml":
      return "Per 100 ml";
    case "per_packet":
      return "Per packet";
    default:
      return "Basis unclear";
  }
}
