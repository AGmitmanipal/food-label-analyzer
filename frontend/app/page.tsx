"use client";

import { useEffect, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import {
  AlertCircle,
  Camera,
  FileSearch,
  CheckCircle2,
  ShieldCheck,
  Database,
  Scale,
} from "lucide-react";

import { Header, type AppView } from "@/components/Header";
import { UploadZone } from "@/components/UploadZone";
import { LoadingView } from "@/components/LoadingView";
import { ResultsDashboard } from "@/components/ResultsDashboard";
import { HistoryView } from "@/components/HistoryView";
import { CompareView } from "@/components/CompareView";
import { analyzeFoodLabel, ApiRequestError, recalculateLabel } from "@/lib/api";
import {
  clearAllSavedReports,
  deleteSavedReport,
  loadSavedReports,
  saveReport,
} from "@/lib/storage";
import { SAMPLE_OAT_BISCUITS_REPORT } from "@/lib/sample-data";
import type { AnalysisResponse, NutritionLabel, SavedReport } from "@/types/nutrition";

export default function HomePage() {
  const [view, setView] = useState<AppView>("home");
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [error, setError] = useState<{ message: string; suggestion?: string | null } | null>(null);
  const [currentReport, setCurrentReport] = useState<AnalysisResponse | null>(null);
  const [currentPreviewUrl, setCurrentPreviewUrl] = useState<string | null>(null);
  const [currentIsSample, setCurrentIsSample] = useState(false);
  const [currentIsSaved, setCurrentIsSaved] = useState(false);
  const [savedReports, setSavedReports] = useState<SavedReport[]>([]);

  useEffect(() => {
    const id = window.setTimeout(() => {
      setSavedReports(loadSavedReports());
    }, 0);
    return () => window.clearTimeout(id);
  }, []);

  const handleAnalyze = async (primaryFile: File, previewUrl: string) => {
    if (isAnalyzing) return;
    setError(null);
    setIsAnalyzing(true);
    setCurrentPreviewUrl(previewUrl);
    setCurrentIsSample(false);
    setCurrentIsSaved(false);

    try {
      const result = await analyzeFoodLabel(primaryFile);
      setCurrentReport(result);
      setView("results");
    } catch (err) {
      if (err instanceof ApiRequestError) {
        setError({ message: err.message, suggestion: err.suggestion });
      } else {
        setError({
          message: "Something went wrong while analyzing your food label.",
          suggestion: "Please try again with a clearer image.",
        });
      }
      setView("home");
    } finally {
      setIsAnalyzing(false);
    }
  };

  const handleTrySample = () => {
    setError(null);
    setCurrentReport(SAMPLE_OAT_BISCUITS_REPORT);
    setCurrentPreviewUrl(null);
    setCurrentIsSample(true);
    setCurrentIsSaved(false);
    setView("results");
  };

  const handleSaveCurrent = () => {
    if (!currentReport || currentIsSaved) return;
    const entry = saveReport(currentReport, currentIsSample);
    setSavedReports((prev) => [entry, ...prev]);
    setCurrentIsSaved(true);
  };

  const handleRecalculate = async (updatedLabel: NutritionLabel) => {
    const recalculated = await recalculateLabel(updatedLabel);
    setCurrentReport(recalculated);
    setCurrentIsSaved(false);
  };

  const handleOpenSaved = (entry: SavedReport) => {
    setCurrentReport(entry.report);
    setCurrentPreviewUrl(null);
    setCurrentIsSample(Boolean(entry.isSample));
    setCurrentIsSaved(true);
    setView("results");
  };

  const handleDeleteSaved = (id: string) => {
    setSavedReports(deleteSavedReport(id));
  };

  const handleClearAll = () => {
    clearAllSavedReports();
    setSavedReports([]);
  };

  return (
    <div className="flex min-h-screen flex-col">
      <Header
        activeView={view}
        onNavigate={(next) => {
          setError(null);
          setView(next);
        }}
        historyCount={savedReports.length}
      />

      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-8 sm:px-6 sm:py-12">
        <AnimatePresence mode="wait">
          {isAnalyzing ? (
            <motion.div
              key="loading"
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -8 }}
              transition={{ duration: 0.2 }}
            >
              <LoadingView />
            </motion.div>
          ) : view === "home" ? (
            <motion.div
              key="home"
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -8 }}
              transition={{ duration: 0.2 }}
              className="space-y-12"
            >
              {/* Hero */}
              <div className="mx-auto max-w-3xl text-center">
                <h1 className="text-4xl font-bold tracking-tight text-[#18221B] sm:text-5xl">
                  Know what you&apos;re eating.
                </h1>
                <p className="mx-auto mt-4 max-w-2xl text-base leading-relaxed text-[#4B554E] sm:text-lg">
                  Upload a food label and understand its ingredients, nutritional value and what
                  each serving means for you.
                </p>
              </div>

              {error && (
                <div className="mx-auto flex max-w-3xl items-start gap-3 rounded-2xl border border-[#FECACA] bg-[#FEE2E2]/80 px-5 py-4 text-sm text-[#991B1B]">
                  <AlertCircle className="mt-0.5 h-5 w-5 shrink-0" />
                  <div>
                    <p className="font-semibold">{error.message}</p>
                    {error.suggestion && (
                      <p className="mt-0.5 text-xs text-[#7F1D1D]">{error.suggestion}</p>
                    )}
                  </div>
                </div>
              )}

              {/* Upload Zone */}
              <div className="mx-auto max-w-3xl">
                <UploadZone
                  onAnalyze={handleAnalyze}
                  onTrySample={handleTrySample}
                  isSubmitting={isAnalyzing}
                />
              </div>

              {/* Three-step explanation */}
              <section className="mx-auto grid max-w-4xl gap-5 sm:grid-cols-3">
                {[
                  {
                    step: "1",
                    title: "Upload your food label",
                    desc: "Take a photo or drop one clear image of the nutrition table or ingredients list.",
                    icon: Camera,
                  },
                  {
                    step: "2",
                    title: "Understand nutrients & ingredients",
                    desc: "See deterministic daily reference percentages, an approximate nutrition estimate, and plain-language ingredient notes.",
                    icon: FileSearch,
                  },
                  {
                    step: "3",
                    title: "Make an informed choice",
                    desc: "Adjust portion sizes locally, compare saved products side by side, or export a PDF summary.",
                    icon: CheckCircle2,
                  },
                ].map((item) => {
                  const Icon = item.icon;
                  return (
                    <div
                      key={item.step}
                      className="rounded-2xl border border-[#E7E5DE] bg-white p-6 shadow-sm"
                    >
                      <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#E9F2EC] text-[#1B4332]">
                        <Icon className="h-5 w-5" />
                      </div>
                      <p className="mt-4 text-xs font-semibold uppercase tracking-wide text-[#40916C]">
                        Step {item.step}
                      </p>
                      <h3 className="mt-1 text-base font-semibold text-[#18221B]">{item.title}</h3>
                      <p className="mt-1.5 text-sm leading-relaxed text-[#5C665E]">{item.desc}</p>
                    </div>
                  );
                })}
              </section>
            </motion.div>
          ) : view === "results" && currentReport ? (
            <motion.div
              key="results"
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -8 }}
              transition={{ duration: 0.2 }}
            >
              <ResultsDashboard
                report={currentReport}
                previewUrl={currentPreviewUrl}
                isSample={currentIsSample}
                isSaved={currentIsSaved}
                onScanAnother={() => {
                  setCurrentReport(null);
                  setView("home");
                }}
                onSaveReport={handleSaveCurrent}
                onCompare={() => setView("compare")}
                onRecalculate={handleRecalculate}
              />
            </motion.div>
          ) : view === "history" ? (
            <motion.div
              key="history"
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -8 }}
              transition={{ duration: 0.2 }}
            >
              <HistoryView
                reports={savedReports}
                onOpen={handleOpenSaved}
                onDelete={handleDeleteSaved}
                onClearAll={handleClearAll}
                onCompare={() => setView("compare")}
              />
            </motion.div>
          ) : view === "compare" ? (
            <motion.div
              key="compare"
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -8 }}
              transition={{ duration: 0.2 }}
            >
              <CompareView reports={savedReports} onBack={() => setView("history")} />
            </motion.div>
          ) : view === "how" ? (
            <motion.div
              key="how"
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -8 }}
              className="mx-auto max-w-3xl space-y-6 rounded-2xl border border-[#E7E5DE] bg-white p-8 shadow-sm"
            >
              <h1 className="text-2xl font-bold text-[#18221B]">How LabelLens Works</h1>
              <p className="text-sm leading-relaxed text-[#4B554E]">
                LabelLens combines Claude Vision for accurate reading of packaged food labels with
                deterministic Python math using WHO, FSSAI, and ICMR-NIN references, plus a
                clearly labeled approximate nutrition estimate
                references.
              </p>
              <div className="space-y-4 text-sm text-[#3D4740]">
                {[
                  {
                    icon: ShieldCheck,
                    title: "Strict image validation & privacy",
                    body: "Images are inspected with Pillow (never trusting file extensions), re-encoded to strip EXIF metadata, uploaded via Anthropic's Files API, and deleted immediately after analysis in a try/finally block.",
                  },
                  {
                    icon: Database,
                    title: "Structured extraction without invented numbers",
                    body: "Claude reads only visible text into a validated Pydantic schema. Unreadable values stay null instead of being replaced with zero or guessed.",
                  },
                  {
                    icon: Scale,
                    title: "Deterministic nutrition math & approximate estimate",
                    body: "Daily reference percentages and unit conversions are computed in Python. The simplified estimate is not an official Nutri-Score and is unavailable when required values are missing or uncertain.",
                  },
                ].map((block) => {
                  const Icon = block.icon;
                  return (
                    <div key={block.title} className="flex gap-3 rounded-xl bg-[#FAF8F4] p-4">
                      <Icon className="mt-0.5 h-5 w-5 shrink-0 text-[#1B4332]" />
                      <div>
                        <h3 className="font-semibold text-[#18221B]">{block.title}</h3>
                        <p className="mt-1 text-xs leading-relaxed text-[#5C665E]">{block.body}</p>
                      </div>
                    </div>
                  );
                })}
              </div>
            </motion.div>
          ) : (
            <motion.div
              key="about"
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -8 }}
              className="mx-auto max-w-3xl space-y-4 rounded-2xl border border-[#E7E5DE] bg-white p-8 shadow-sm"
            >
              <h1 className="text-2xl font-bold text-[#18221B]">About LabelLens</h1>
              <p className="text-sm leading-relaxed text-[#4B554E]">
                LabelLens is an educational food label analysis tool built to make packaged food
                nutrition facts, allergens, and ingredients easier to read.
              </p>
              <p className="text-sm leading-relaxed text-[#4B554E]">
                Reference benchmarks are sourced from WHO, FSSAI, ICMR-NIN, Codex General Standard
                for Food Additives, and Santé publique France (Nutri-Score background information; the LabelLens estimate is not officially validated).
              </p>
              <p className="rounded-xl bg-[#FAF8F4] p-4 text-xs leading-relaxed text-[#5C665E]">
                Disclaimer: LabelLens provides general nutritional information for educational
                purposes only. It is not medical advice, and individual dietary needs vary.
              </p>
            </motion.div>
          )}
        </AnimatePresence>
      </main>

      <footer className="border-t border-[#E7E5DE] bg-[#FAF8F4] py-6 text-center text-xs text-[#6B7280]">
        <div className="mx-auto max-w-6xl px-4">
          LabelLens • Educational nutrition insights grounded in WHO, FSSAI &amp; ICMR-NIN references • History stays on your device
        </div>
      </footer>
    </div>
  );
}
