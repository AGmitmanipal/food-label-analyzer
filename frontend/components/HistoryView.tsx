"use client";

import { Trash2, Eye, GitCompareArrows, HardDrive } from "lucide-react";
import type { SavedReport } from "@/types/nutrition";
import { cn, getEstimateGrade, getNutriScoreColor } from "@/lib/utils";

interface HistoryViewProps {
  reports: SavedReport[];
  onOpen: (entry: SavedReport) => void;
  onDelete: (id: string) => void;
  onClearAll: () => void;
  onCompare: () => void;
}

export function HistoryView({
  reports,
  onOpen,
  onDelete,
  onClearAll,
  onCompare,
}: HistoryViewProps) {
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-[#18221B]">Scan History</h1>
          <p className="mt-1 flex items-center gap-1.5 text-sm text-[#5C665E]">
            <HardDrive className="h-4 w-4 text-[#1B4332]" />
            Reports are stored only on this device (local storage). Original images are not saved.
          </p>
        </div>

        {reports.length > 0 && (
          <div className="flex gap-2">
            {reports.length >= 2 && (
              <button
                type="button"
                onClick={onCompare}
                className="inline-flex items-center gap-1.5 rounded-xl bg-[#1B4332] px-3.5 py-2 text-sm font-medium text-white hover:bg-[#143326]"
              >
                <GitCompareArrows className="h-4 w-4" />
                Compare products
              </button>
            )}
            <button
              type="button"
              onClick={onClearAll}
              className="rounded-xl border border-[#FECACA] bg-white px-3.5 py-2 text-sm font-medium text-[#991B1B] hover:bg-[#FEE2E2]/50"
            >
              Clear all
            </button>
          </div>
        )}
      </div>

      {reports.length === 0 ? (
        <div className="rounded-2xl border border-[#E7E5DE] bg-white p-10 text-center">
          <p className="text-sm font-medium text-[#3D4740]">No saved reports yet.</p>
          <p className="mt-1 text-xs text-[#6B7280]">
            Analyze a food label and click &ldquo;Save report&rdquo; to keep it here for future comparison.
          </p>
        </div>
      ) : (
        <div className="grid gap-3 sm:grid-cols-2">
          {reports.map((entry) => {
            const grade = getEstimateGrade(entry.report.nutrition_score);
            const gc = getNutriScoreColor(grade);
            return (
              <div
                key={entry.id}
                className="flex items-center justify-between gap-4 rounded-2xl border border-[#E7E5DE] bg-white p-4 shadow-sm"
              >
                <div className="flex min-w-0 items-center gap-3.5">
                  <span
                    className={cn(
                      "flex h-11 w-11 shrink-0 items-center justify-center rounded-xl text-base font-bold",
                      grade ? cn(gc.bg, gc.text) : "bg-[#EFECE4] text-[#6B7280]",
                    )}
                  >
                    {grade || "—"}
                  </span>
                  <div className="min-w-0">
                    <p className="truncate text-sm font-semibold text-[#18221B]">
                      {entry.report.product_name || "Unnamed product"}
                    </p>
                    <p className="truncate text-xs text-[#5C665E]">
                      {entry.report.brand || entry.report.product_category || "Packaged food"} •{" "}
                      {new Date(entry.savedAt).toLocaleDateString()}
                    </p>
                  </div>
                </div>

                <div className="flex shrink-0 items-center gap-1">
                  <button
                    type="button"
                    onClick={() => onOpen(entry)}
                    aria-label="Open report"
                    className="rounded-lg p-2 text-[#1B4332] hover:bg-[#E9F2EC]"
                  >
                    <Eye className="h-4 w-4" />
                  </button>
                  <button
                    type="button"
                    onClick={() => onDelete(entry.id)}
                    aria-label="Delete report"
                    className="rounded-lg p-2 text-[#6B7280] hover:bg-[#FEE2E2] hover:text-[#991B1B]"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
