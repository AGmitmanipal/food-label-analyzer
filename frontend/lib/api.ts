import type { AnalysisResponse, ApiErrorDetail, NutritionLabel } from "@/types/nutrition";

const API_BASE = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000").replace(/\/$/, "");

export class ApiRequestError extends Error {
  code: string;
  suggestion?: string | null;
  status: number;

  constructor(status: number, detail: ApiErrorDetail) {
    super(detail.message);
    this.status = status;
    this.code = detail.error_code;
    this.suggestion = detail.suggestion;
  }
}

async function parseErrorResponse(resp: Response): Promise<ApiRequestError> {
  try {
    const json = await resp.json();
    const detail = json?.detail;
    if (detail && typeof detail === "object" && "message" in detail) {
      return new ApiRequestError(resp.status, detail as ApiErrorDetail);
    }
    if (typeof detail === "string") {
      return new ApiRequestError(resp.status, { error_code: "API_ERROR", message: detail });
    }
  } catch {
    // Fallback below
  }
  return new ApiRequestError(resp.status, {
    error_code: "NETWORK_OR_SERVER_ERROR",
    message: "The server returned an unexpected error. Please try again.",
  });
}

export async function analyzeFoodLabel(primaryFile: File): Promise<AnalysisResponse> {
  const formData = new FormData();
  formData.append("file", primaryFile);

  let resp: Response;
  try {
    resp = await fetch(`${API_BASE}/api/analyze`, {
      method: "POST",
      body: formData,
    });
  } catch {
    throw new ApiRequestError(0, {
      error_code: "NETWORK_ERROR",
      message: "Unable to reach the LabelLens backend server.",
      suggestion: `Make sure the FastAPI server is running at ${API_BASE}.`,
    });
  }

  if (!resp.ok) {
    throw await parseErrorResponse(resp);
  }
  return (await resp.json()) as AnalysisResponse;
}

export async function recalculateLabel(label: NutritionLabel): Promise<AnalysisResponse> {
  let resp: Response;
  try {
    resp = await fetch(`${API_BASE}/api/recalculate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(label),
    });
  } catch {
    throw new ApiRequestError(0, {
      error_code: "NETWORK_ERROR",
      message: "Unable to reach the LabelLens backend to recalculate.",
    });
  }

  if (!resp.ok) {
    throw await parseErrorResponse(resp);
  }
  return (await resp.json()) as AnalysisResponse;
}
