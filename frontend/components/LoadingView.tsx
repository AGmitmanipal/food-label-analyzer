"use client";

import { Loader2, ShieldCheck } from "lucide-react";

const PIPELINE_STAGES = [
  "Validating image contents & format",
  "Uploading food label securely",
  "Extracting nutritional information",
  "Analyzing ingredients & daily references",
  "Preparing your nutrition report",
];

export function LoadingView() {
  return (
    <div className="mx-auto max-w-xl rounded-2xl border border-[#E7E5DE] bg-white p-8 text-center shadow-sm sm:p-10">
      <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-[#E9F2EC] text-[#1B4332]">
        <Loader2 className="h-7 w-7 animate-spin" />
      </div>

      <h2 className="mt-5 text-xl font-semibold text-[#18221B]">
        Analyzing your food label…
      </h2>
      <p className="mt-2 text-sm text-[#5C665E]">
        This usually takes a few seconds. Your photo is processed securely and deleted right after
        extraction.
      </p>

      {/* Indeterminate progress bar (no fake percentages) */}
      <div className="mt-6 h-1.5 w-full overflow-hidden rounded-full bg-[#EFECE4]">
        <div className="h-full w-1/3 animate-pulse rounded-full bg-[#1B4332]" />
      </div>

      <ul className="mt-6 space-y-2.5 text-left text-sm text-[#4B554E]">
        {PIPELINE_STAGES.map((stage) => (
          <li key={stage} className="flex items-center gap-2.5 rounded-lg bg-[#FAF8F4] px-3.5 py-2">
            <span className="h-2 w-2 rounded-full bg-[#40916C]" />
            <span>{stage}</span>
          </li>
        ))}
      </ul>

      <p className="mt-6 inline-flex items-center gap-1.5 text-xs text-[#6B7280]">
        <ShieldCheck className="h-3.5 w-3.5 text-[#1B4332]" />
        Uploaded images are not stored on our server.
      </p>
    </div>
  );
}
