import { jsPDF } from "jspdf";
import type { AnalysisResponse } from "@/types/nutrition";
import { formatAmount, formatBasisLabel, getEstimateGrade } from "@/lib/utils";

export function downloadReportPdf(report: AnalysisResponse): void {
  const doc = new jsPDF({ unit: "pt", format: "a4" });
  const pageWidth = doc.internal.pageSize.getWidth();
  const margin = 40;
  const contentWidth = pageWidth - margin * 2;
  let y = 48;

  const ensureSpace = (needed: number) => {
    if (y + needed > doc.internal.pageSize.getHeight() - 48) {
      doc.addPage();
      y = 48;
    }
  };

  // Header bar
  doc.setFillColor(27, 67, 50);
  doc.rect(0, 0, pageWidth, 64, "F");
  doc.setTextColor(255, 255, 255);
  doc.setFont("helvetica", "bold");
  doc.setFontSize(18);
  doc.text("LabelLens Nutrition Report", margin, 38);
  doc.setFont("helvetica", "normal");
  doc.setFontSize(10);
  doc.text(`Generated ${new Date().toLocaleDateString()}`, pageWidth - margin, 38, {
    align: "right",
  });

  y = 92;
  doc.setTextColor(24, 24, 27);
  doc.setFont("helvetica", "bold");
  doc.setFontSize(16);
  doc.text(report.product_name || "Unnamed Food Product", margin, y);
  y += 18;

  doc.setFont("helvetica", "normal");
  doc.setFontSize(10);
  doc.setTextColor(82, 82, 91);
  const metaParts = [
    report.brand ? `Brand: ${report.brand}` : null,
    report.product_category ? `Category: ${report.product_category}` : null,
    `Basis: ${formatBasisLabel(report.active_basis)}`,
  ].filter(Boolean);
  doc.text(metaParts.join("  •  "), margin, y);
  y += 24;

  // Score Box
  const score = report.nutrition_score;
  const estimateGrade = getEstimateGrade(score);
  doc.setFillColor(245, 244, 239);
  doc.roundedRect(margin, y, contentWidth, 60, 6, 6, "F");
  doc.setTextColor(27, 67, 50);
  doc.setFont("helvetica", "bold");
  doc.setFontSize(12);
  const gradeText = score.is_available
    ? `LabelLens approximate estimate: ${estimateGrade} (not official Nutri-Score; ${score.display_score_0_100}/100 app-specific view)`
    : "Score unavailable (required per-100 g/ml values, category, or basis are missing or uncertain)";
  doc.text(gradeText, margin + 12, y + 22);
  doc.setFont("helvetica", "normal");
  doc.setFontSize(9);
  doc.setTextColor(63, 63, 70);
  const summaryLines = doc.splitTextToSize(score.summary, contentWidth - 24);
  doc.text(summaryLines, margin + 12, y + 38);
  y += 78;

  // Nutrient Table
  doc.setTextColor(27, 67, 50);
  doc.setFont("helvetica", "bold");
  doc.setFontSize(12);
  doc.text("Detailed Nutrition Breakdown", margin, y);
  y += 16;

  doc.setFillColor(231, 229, 222);
  doc.rect(margin, y, contentWidth, 20, "F");
  doc.setFontSize(9);
  doc.setTextColor(24, 24, 27);
  doc.text("Nutrient", margin + 8, y + 13);
  doc.text("Amount", margin + 185, y + 13);
  doc.text("Daily Ref", margin + 275, y + 13);
  doc.text("% Daily", margin + 355, y + 13);
  doc.text("Assessment", margin + 425, y + 13);
  y += 22;

  doc.setFont("helvetica", "normal");
  for (const n of report.nutrient_assessments) {
    ensureSpace(20);
    doc.setTextColor(39, 39, 42);
    doc.text(n.display_name, margin + 8, y + 12);
    doc.text(formatAmount(n.amount, n.unit), margin + 185, y + 12);
    doc.text(formatAmount(n.reference_amount, n.reference_unit, 0), margin + 275, y + 12);
    doc.text(n.daily_percentage != null ? `${n.daily_percentage}%` : "—", margin + 355, y + 12);
    doc.text(n.assessment_label, margin + 425, y + 12);
    doc.setDrawColor(235, 233, 227);
    doc.line(margin, y + 18, margin + contentWidth, y + 18);
    y += 18;
  }

  y += 18;
  ensureSpace(60);

  // Consumption Guidance
  doc.setTextColor(27, 67, 50);
  doc.setFont("helvetica", "bold");
  doc.setFontSize(12);
  doc.text("Consumption Guidance", margin, y);
  y += 16;
  doc.setFont("helvetica", "normal");
  doc.setFontSize(9.5);
  doc.setTextColor(39, 39, 42);
  const gLines = doc.splitTextToSize(report.consumption_guidance.plain_language_summary, contentWidth);
  doc.text(gLines, margin, y);
  y += gLines.length * 13 + 10;

  if (report.ingredient_assessments.length > 0) {
    ensureSpace(40);
    doc.setTextColor(27, 67, 50);
    doc.setFont("helvetica", "bold");
    doc.setFontSize(12);
    doc.text("Ingredients", margin, y);
    y += 16;
    doc.setFont("helvetica", "normal");
    doc.setFontSize(9);
    doc.setTextColor(63, 63, 70);
    const ingLine = report.ingredient_assessments
      .map((i) => `${i.name} (${i.assessment_label})`)
      .join(", ");
    const ingLines = doc.splitTextToSize(ingLine, contentWidth);
    ensureSpace(ingLines.length * 12);
    doc.text(ingLines, margin, y);
    y += ingLines.length * 12 + 16;
  }

  // Footer disclaimer
  ensureSpace(40);
  doc.setDrawColor(220, 220, 214);
  doc.line(margin, y, margin + contentWidth, y);
  y += 14;
  doc.setFontSize(8);
  doc.setTextColor(113, 113, 122);
  const discLines = doc.splitTextToSize(report.consumption_guidance.disclaimer, contentWidth);
  doc.text(discLines, margin, y);

  const safeFile = (report.product_name || "labellens-report")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "");
  doc.save(`${safeFile || "labellens-report"}.pdf`);
}
