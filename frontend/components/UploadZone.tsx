"use client";

import { useRef, useState } from "react";
import { Upload, Camera, X, ShieldCheck, AlertCircle, Image as ImageIcon } from "lucide-react";
import { cn } from "@/lib/utils";

const ALLOWED_TYPES = new Set(["image/jpeg", "image/png", "image/webp"]);
const MAX_SIZE_MB = 10;
const MAX_SIZE_BYTES = MAX_SIZE_MB * 1024 * 1024;

interface UploadZoneProps {
  onAnalyze: (file: File, previewUrl: string) => void;
  onTrySample: () => void;
  isSubmitting: boolean;
}

export function UploadZone({ onAnalyze, onTrySample, isSubmitting }: UploadZoneProps) {
  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [validationError, setValidationError] = useState<string | null>(null);
  const [isDragging, setIsDragging] = useState(false);

  const fileInputRef = useRef<HTMLInputElement>(null);
  const cameraInputRef = useRef<HTMLInputElement>(null);

  const handleSelectFile = (selected: File) => {
    if (!ALLOWED_TYPES.has(selected.type)) {
      setValidationError("Unsupported format. Please upload a JPEG, PNG, or WebP image.");
      return;
    }
    if (selected.size === 0) {
      setValidationError("The selected file is empty.");
      return;
    }
    if (selected.size > MAX_SIZE_BYTES) {
      setValidationError(`Image must be ${MAX_SIZE_MB} MB or smaller.`);
      return;
    }
    setValidationError(null);
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setFile(selected);
    setPreviewUrl(URL.createObjectURL(selected));
  };

  const handleRemove = () => {
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setFile(null);
    setPreviewUrl(null);
  };

  const onDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    const dropped = e.dataTransfer.files?.[0];
    if (dropped) handleSelectFile(dropped);
  };

  return (
    <div className="space-y-4">
      {!previewUrl ? (
        <div
          onDragOver={(e) => {
            e.preventDefault();
            setIsDragging(true);
          }}
          onDragLeave={() => setIsDragging(false)}
          onDrop={onDrop}
          className={cn(
            "relative flex flex-col items-center justify-center rounded-2xl border-2 border-dashed p-8 text-center transition-all sm:p-12",
            isDragging
              ? "border-[#1B4332] bg-[#E9F2EC]"
              : "border-[#CFCBC0] bg-white hover:border-[#40916C] hover:bg-[#FCFBF8]",
          )}
        >
          <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-[#E9F2EC] text-[#1B4332]">
            <Upload className="h-7 w-7" />
          </div>
          <h2 className="mt-4 text-lg font-semibold text-[#18221B]">
            Upload one food-label image
          </h2>
          <p className="mt-1 max-w-md text-sm text-[#5C665E]">
            Only one image can be analyzed at a time. Include the nutrition facts and ingredients panels in the same photo if you want both read.
          </p>

          <div className="mt-6 flex flex-wrap items-center justify-center gap-3">
            <button
              type="button"
              onClick={() => fileInputRef.current?.click()}
              className="inline-flex items-center gap-2 rounded-xl bg-[#1B4332] px-5 py-2.5 text-sm font-medium text-white shadow-sm transition-colors hover:bg-[#143326]"
            >
              <ImageIcon className="h-4 w-4" />
              Browse file
            </button>
            <button
              type="button"
              onClick={() => cameraInputRef.current?.click()}
              className="inline-flex items-center gap-2 rounded-xl border border-[#D4D1C7] bg-[#FAF8F4] px-5 py-2.5 text-sm font-medium text-[#18221B] transition-colors hover:bg-[#EFECE4]"
            >
              <Camera className="h-4 w-4" />
              Take photo
            </button>
          </div>

          <p className="mt-5 text-xs text-[#737B75]">
            Supported formats: JPEG, PNG, WebP • Max {MAX_SIZE_MB} MB
          </p>
        </div>
      ) : (
        <div className="rounded-2xl border border-[#E7E5DE] bg-white p-5 shadow-sm">
          <div className="relative overflow-hidden rounded-xl border border-[#E7E5DE] bg-[#FAF8F4]">
            <img
              src={previewUrl}
              alt="Uploaded food label preview"
              className="mx-auto max-h-72 w-full object-contain p-3"
            />
            <div className="flex items-center justify-between border-t border-[#E7E5DE] bg-white px-3.5 py-2.5">
              <div className="min-w-0">
                <p className="truncate text-sm font-medium text-[#18221B]">{file?.name}</p>
                <p className="text-xs text-[#6B7280]">Food label photo</p>
              </div>
              <button
                type="button"
                onClick={handleRemove}
                aria-label="Remove image"
                className="rounded-lg p-1.5 text-[#6B7280] hover:bg-[#FEE2E2] hover:text-[#B91C1C]"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
          </div>

          <div className="mt-5 flex flex-wrap items-center justify-between gap-3">
            <button
              type="button"
              onClick={() => fileInputRef.current?.click()}
              className="text-sm font-medium text-[#4B554E] hover:text-[#1B4332] hover:underline"
            >
              Replace photo
            </button>
            <button
              type="button"
              disabled={isSubmitting || !file}
              onClick={() => {
                if (file && previewUrl) {
                  onAnalyze(file, previewUrl);
                }
              }}
              className="inline-flex items-center gap-2 rounded-xl bg-[#1B4332] px-6 py-3 text-sm font-semibold text-white shadow-sm transition-colors hover:bg-[#143326] disabled:cursor-not-allowed disabled:opacity-60"
            >
              Analyze Food Label
            </button>
          </div>
        </div>
      )}

      <input
        ref={fileInputRef}
        type="file"
        accept="image/jpeg,image/png,image/webp"
        className="hidden"
        onChange={(e) => {
          const f = e.target.files?.[0];
          if (f) handleSelectFile(f);
          e.target.value = "";
        }}
      />
      <input
        ref={cameraInputRef}
        type="file"
        accept="image/jpeg,image/png,image/webp"
        capture="environment"
        className="hidden"
        onChange={(e) => {
          const f = e.target.files?.[0];
          if (f) handleSelectFile(f);
          e.target.value = "";
        }}
      />

      {validationError && (
        <div className="flex items-start gap-2.5 rounded-xl border border-[#FECACA] bg-[#FEE2E2]/70 px-4 py-3 text-sm text-[#991B1B]">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{validationError}</span>
        </div>
      )}

      <div className="flex flex-col items-start justify-between gap-3 rounded-xl border border-[#E7E5DE] bg-[#F5F3EC] px-4 py-3 text-xs text-[#4B554E] sm:flex-row sm:items-center">
        <div className="flex items-center gap-2">
          <ShieldCheck className="h-4 w-4 shrink-0 text-[#1B4332]" />
          <span>
            Your photo is sent securely to the Anthropic API for extraction and deleted immediately
            after processing.
          </span>
        </div>
        <button
          type="button"
          onClick={onTrySample}
          className="shrink-0 font-semibold text-[#1B4332] hover:underline"
        >
          Try sample label →
        </button>
      </div>
    </div>
  );
}
