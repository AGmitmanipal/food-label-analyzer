"use client";

import { useState } from "react";
import { X, RefreshCw } from "lucide-react";
import type { NutritionColumn, NutritionLabel } from "@/types/nutrition";

interface LabelEditorModalProps {
  label: NutritionLabel;
  onClose: () => void;
  onRecalculate: (updated: NutritionLabel) => Promise<void>;
}

type EditableKey =
  | "energy_kcal"
  | "protein"
  | "carbohydrates"
  | "total_sugars"
  | "added_sugars"
  | "total_fat"
  | "saturated_fat"
  | "trans_fat"
  | "dietary_fibre"
  | "sodium";

const FIELDS: { key: EditableKey; label: string; unit: string }[] = [
  { key: "energy_kcal", label: "Energy", unit: "kcal" },
  { key: "protein", label: "Protein", unit: "g" },
  { key: "carbohydrates", label: "Carbohydrates", unit: "g" },
  { key: "total_sugars", label: "Total Sugars", unit: "g" },
  { key: "added_sugars", label: "Added Sugars", unit: "g" },
  { key: "total_fat", label: "Total Fat", unit: "g" },
  { key: "saturated_fat", label: "Saturated Fat", unit: "g" },
  { key: "trans_fat", label: "Trans Fat", unit: "g" },
  { key: "dietary_fibre", label: "Dietary Fibre", unit: "g" },
  { key: "sodium", label: "Sodium", unit: "mg" },
];

export function LabelEditorModal({ label, onClose, onRecalculate }: LabelEditorModalProps) {
  const [productName, setProductName] = useState(label.product_name || "");
  const [brand, setBrand] = useState(label.brand || "");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const initialCol: NutritionColumn = label.nutrition_columns[0] || {
    basis: "per_100g",
    vitamins_and_minerals: [],
  };

  const [values, setValues] = useState<Record<EditableKey, string>>(() => {
    const map = {} as Record<EditableKey, string>;
    for (const f of FIELDS) {
      const nv = initialCol[f.key];
      map[f.key] = nv?.amount != null ? String(nv.amount) : "";
    }
    return map;
  });

  const handleSave = async () => {
    setSaving(true);
    setError(null);
    try {
      const updatedCol: NutritionColumn = { ...initialCol };
      for (const f of FIELDS) {
        const raw = values[f.key].trim();
        if (!raw) {
          updatedCol[f.key] = null;
        } else {
          const num = Number(raw);
          if (!Number.isFinite(num) || num < 0) {
            setError(`${f.label} must be a non-negative number.`);
            setSaving(false);
            return;
          }
          updatedCol[f.key] = {
            name: f.label,
            amount: num,
            unit: f.unit,
            basis: initialCol.basis,
            is_uncertain: false,
          };
        }
      }

      const nextLabel: NutritionLabel = {
        ...label,
        product_name: productName.trim() || null,
        brand: brand.trim() || null,
        nutrition_columns: [updatedCol, ...label.nutrition_columns.slice(1)],
      };
      await onRecalculate(nextLabel);
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to recalculate report.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4 backdrop-blur-xs">
      <div className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-2xl border border-[#E7E5DE] bg-white p-6 shadow-xl">
        <div className="flex items-start justify-between gap-3">
          <div>
            <h3 className="text-lg font-semibold text-[#18221B]">
              Review & Correct Extracted Data
            </h3>
            <p className="mt-0.5 text-xs text-[#5C665E]">
              Adjust any unclear reading below. Recalculating runs deterministic math only (no extra AI call).
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close editor"
            className="rounded-lg p-1.5 text-[#6B7280] hover:bg-[#EFECE4]"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="mt-5 grid gap-3 sm:grid-cols-2">
          <div>
            <label className="text-xs font-medium text-[#4B554E]">Product name</label>
            <input
              type="text"
              value={productName}
              onChange={(e) => setProductName(e.target.value)}
              className="mt-1 w-full rounded-xl border border-[#D4D1C7] px-3 py-2 text-sm focus:border-[#1B4332] focus:outline-none"
            />
          </div>
          <div>
            <label className="text-xs font-medium text-[#4B554E]">Brand</label>
            <input
              type="text"
              value={brand}
              onChange={(e) => setBrand(e.target.value)}
              className="mt-1 w-full rounded-xl border border-[#D4D1C7] px-3 py-2 text-sm focus:border-[#1B4332] focus:outline-none"
            />
          </div>
        </div>

        <div className="mt-4">
          <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-[#5C665E]">
            Values ({initialCol.basis.replace("_", " ")})
          </p>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
            {FIELDS.map((f) => (
              <div key={f.key}>
                <label className="text-xs font-medium text-[#4B554E]">
                  {f.label} ({f.unit})
                </label>
                <input
                  type="number"
                  step="0.1"
                  min={0}
                  value={values[f.key]}
                  onChange={(e) => setValues((prev) => ({ ...prev, [f.key]: e.target.value }))}
                  placeholder="—"
                  className="mt-1 w-full rounded-xl border border-[#D4D1C7] px-3 py-1.5 text-sm focus:border-[#1B4332] focus:outline-none"
                />
              </div>
            ))}
          </div>
        </div>

        {error && (
          <p className="mt-4 rounded-xl bg-[#FEE2E2] px-3 py-2 text-xs text-[#991B1B]">{error}</p>
        )}

        <div className="mt-6 flex items-center justify-end gap-2">
          <button
            type="button"
            onClick={onClose}
            className="rounded-xl border border-[#D4D1C7] px-4 py-2 text-sm font-medium text-[#4B554E] hover:bg-[#FAF8F4]"
          >
            Cancel
          </button>
          <button
            type="button"
            disabled={saving}
            onClick={handleSave}
            className="inline-flex items-center gap-2 rounded-xl bg-[#1B4332] px-5 py-2 text-sm font-semibold text-white hover:bg-[#143326] disabled:opacity-60"
          >
            <RefreshCw className={`h-4 w-4 ${saving ? "animate-spin" : ""}`} />
            Recalculate Report
          </button>
        </div>
      </div>
    </div>
  );
}
