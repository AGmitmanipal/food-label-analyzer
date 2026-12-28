import type { AnalysisResponse, SavedReport } from "@/types/nutrition";

const STORAGE_KEY = "labellens_saved_reports_v1";

export function loadSavedReports(): SavedReport[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

export function saveReport(report: AnalysisResponse, isSample = false): SavedReport {
  const existing = loadSavedReports();
  const entry: SavedReport = {
    id: `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
    savedAt: new Date().toISOString(),
    isSample,
    report,
  };
  const next = [entry, ...existing].slice(0, 30);
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(next));
  } catch {
    // Ignore storage quota errors gracefully
  }
  return entry;
}

export function deleteSavedReport(id: string): SavedReport[] {
  const next = loadSavedReports().filter((item) => item.id !== id);
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(next));
  } catch {
    // Ignore
  }
  return next;
}

export function clearAllSavedReports(): void {
  try {
    window.localStorage.removeItem(STORAGE_KEY);
  } catch {
    // Ignore
  }
}
