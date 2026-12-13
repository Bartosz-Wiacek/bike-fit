export type BikeType = "road" | "triathlon_aero";
export type FitGoal = "comfort" | "balanced" | "performance";

export type FitSession = {
  id: string;
  bikeType: BikeType;
  goal: FitGoal;
  status: string;
  notes?: string | null;
  createdAt: string;
  updatedAt?: string;
  selectedFrames?: SelectedFrameIds | null;
  frames?: ExtractedFrame[];
};

export type ExtractedFrame = {
  id: string;
  timestampSeconds: number;
  imageUrl: string;
};

export type SelectedFrameIds = {
  bottom: string;
  top: string;
  stable: string;
};

export type CreateFitSessionRequest = {
  bikeType: BikeType;
  goal: FitGoal;
  notes?: string | null;
};

export type UploadVideoResponse = {
  fitId: string;
  video: {
    id: string;
    filename: string;
    durationSeconds?: number | null;
    fps?: number | null;
    width?: number | null;
    height?: number | null;
  };
  status: "video_uploaded";
};

export type ExtractFramesResponse = {
  fitId: string;
  status: "frames_extracted";
  frames: ExtractedFrame[];
};

export type SaveSelectedFramesRequest = {
  bottomFrameId: string;
  topFrameId: string;
  stableFrameId: string;
};

export type SaveSelectedFramesResponse = {
  fitId: string;
  status: "frames_selected";
  selectedFrames: SelectedFrameIds;
};

export type AnalyzeFitResponse = {
  fitId: string;
  status: "completed" | "failed";
  reportId: string;
};

export type ReportStatus = "good" | "needs_adjustment" | "low_confidence" | "failed";

export type MeasurementStatus =
  | "below_range"
  | "within_range"
  | "above_range"
  | "informational"
  | "invalid";

export type FitReport = {
  fitId: string;
  bikeType: BikeType;
  goal: FitGoal;
  summary: {
    status: ReportStatus;
    message: string;
  };
  measurements: Record<MeasurementName, MeasurementValue>;
  recommendations: Recommendation[];
  warnings: ReportWarning[];
  frames: Record<FrameType, FitReportFrame>;
};

export type MeasurementName =
  | "kneeAngleBottom"
  | "hipAngleTop"
  | "torsoAngle"
  | "shoulderAngle"
  | "elbowAngle";

export type MeasurementConfidence = "high" | "medium" | "low";

export type MeasurementValue = {
  value: number;
  unit: "degrees";
  targetRange?: {
    min: number;
    max: number;
  } | null;
  status: MeasurementStatus;
  confidence?: MeasurementConfidence | null;
};

export type Recommendation = {
  area: string;
  severity: "info" | "low" | "medium" | "high";
  message: string;
  nextAction?: string | null;
};

export type ReportWarning = {
  code: string;
  message: string;
};

export type FrameType = "bottom" | "top" | "stable";

export type FitReportFrame = {
  frameId: string;
  imageUrl: string;
  overlayImageUrl?: string | null;
};

export type CompareSessionsResponse = {
  beforeFitId: string;
  afterFitId: string;
  differences: Partial<Record<MeasurementName, CompareMeasurementDifference>>;
  summary: string;
};

export type CompareMeasurementDifference = {
  before: number;
  after: number;
  change: number;
  unit: "degrees";
};

type ApiErrorResponse = {
  error?: {
    code?: string;
    message?: string;
    details?: Record<string, unknown>;
  };
};

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

// Generous ceilings so normal operations never trip; they only turn an
// otherwise-indefinite hang (dead/unreachable server) into a clear error.
const DEFAULT_TIMEOUT_MS = 30_000;
const UPLOAD_TIMEOUT_MS = 30 * 60_000;
const ANALYZE_TIMEOUT_MS = 5 * 60_000;

function fitUrl(fitId: string): string {
  if (!/^fit_[a-zA-Z0-9_-]+$/.test(fitId)) {
    throw new Error("Check the fit ID and try again.");
  }
  return `${API_URL}/fits/${fitId}`;
}

export function assetUrl(path: string): string {
  if (path.startsWith("http://") || path.startsWith("https://")) {
    return path;
  }

  return `${API_URL}${path}`;
}

async function fetchWithTimeout(
  url: string,
  options: RequestInit = {},
  timeoutMs: number = DEFAULT_TIMEOUT_MS
): Promise<Response> {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), timeoutMs);

  try {
    return await fetch(url, { ...options, signal: controller.signal });
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") {
      throw new Error("The request timed out. Check your connection and try again.");
    }

    throw new Error("Could not reach the analysis service. Check your connection and try again.");
  } finally {
    clearTimeout(timeout);
  }
}

export async function createFitSession(request: CreateFitSessionRequest): Promise<FitSession> {
  const response = await fetchWithTimeout(`${API_URL}/fits`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify(request)
  });

  return parseResponse<FitSession>(response);
}

export async function uploadVideo(fitId: string, file: File): Promise<UploadVideoResponse> {
  const formData = new FormData();
  formData.append("file", file);

  const response = await fetchWithTimeout(
    `${fitUrl(fitId)}/video`,
    {
      method: "POST",
      body: formData
    },
    UPLOAD_TIMEOUT_MS
  );

  return parseResponse<UploadVideoResponse>(response);
}

export async function extractFrames(fitId: string, frameCount = 24): Promise<ExtractFramesResponse> {
  const response = await fetchWithTimeout(`${fitUrl(fitId)}/extract-frames`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({ frameCount })
  });

  return parseResponse<ExtractFramesResponse>(response);
}

export async function getFitSession(fitId: string): Promise<FitSession> {
  const response = await fetchWithTimeout(`${fitUrl(fitId)}`, {
    method: "GET",
    cache: "no-store"
  });

  return parseResponse<FitSession>(response);
}

export async function saveSelectedFrames(
  fitId: string,
  request: SaveSelectedFramesRequest
): Promise<SaveSelectedFramesResponse> {
  const response = await fetchWithTimeout(`${fitUrl(fitId)}/selected-frames`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify(request)
  });

  return parseResponse<SaveSelectedFramesResponse>(response);
}

export async function analyzeFitSession(fitId: string): Promise<AnalyzeFitResponse> {
  const response = await fetchWithTimeout(
    `${fitUrl(fitId)}/analyze`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify({})
    },
    ANALYZE_TIMEOUT_MS
  );

  return parseResponse<AnalyzeFitResponse>(response);
}

export async function getFitReport(fitId: string): Promise<FitReport> {
  const response = await fetchWithTimeout(`${fitUrl(fitId)}/report`, {
    method: "GET",
    cache: "no-store"
  });

  return parseResponse<FitReport>(response);
}

export async function compareFitSessions(
  beforeFitId: string,
  afterFitId: string
): Promise<CompareSessionsResponse> {
  const params = new URLSearchParams({
    beforeFitId,
    afterFitId
  });
  const response = await fetchWithTimeout(`${API_URL}/fits/compare?${params.toString()}`, {
    method: "GET",
    cache: "no-store"
  });

  return parseResponse<CompareSessionsResponse>(response);
}

async function parseResponse<T>(response: Response): Promise<T> {
  const payload = (await response.json().catch(() => null)) as ApiErrorResponse | T | null;

  if (!response.ok) {
    const apiError = isApiErrorResponse(payload) ? payload.error : undefined;
    const message = apiError?.message ?? `Request failed with status ${response.status}.`;
    throw new Error(message);
  }

  if (!payload || typeof payload !== "object" || Array.isArray(payload) || isApiErrorResponse(payload)) {
    throw new Error("The analysis service returned an unexpected response. Please try again.");
  }
  return payload as T;
}

function isApiErrorResponse(payload: unknown): payload is ApiErrorResponse {
  return typeof payload === "object" && payload !== null && "error" in payload;
}
