import type {
  ApiEnvelope,
  AudioAsset,
  DailyTaskItem,
  LearningPathResponse,
  MistakeItem,
  PracticeSession,
  Recommendations,
  Report,
  Scenario,
  ScenarioPhrase,
  ScenarioRubric,
  Turn,
  User,
  VocabularyItem,
} from "@/types/api";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

async function readErrorMessage(response: Response): Promise<string> {
  const body = await response.text();
  try {
    const parsed = JSON.parse(body) as { detail?: unknown };
    if (typeof parsed.detail === "string" && parsed.detail.length > 0) {
      return parsed.detail;
    }
  } catch {
    // Body was not JSON; fall back to the raw text below.
  }
  return body;
}

const LOGIN_PATH = "/auth/login";

// Auth endpoints handle their own 401s inline (e.g. wrong password on the
// login form), so they are excluded from the global session-expiry redirect.
const AUTH_ENDPOINTS = new Set([
  "/api/v1/auth/login",
  "/api/v1/auth/logout",
  "/api/v1/auth/refresh",
  "/api/v1/auth/register",
]);

function isAuthEndpoint(path: string): boolean {
  return AUTH_ENDPOINTS.has(path.split("?")[0]);
}

// When an authenticated request returns 401 the HttpOnly cookie session is no
// longer usable. Bounce the user to login while avoiding SSR and auth routes.
function handleUnauthenticated(): void {
  if (typeof window === "undefined") {
    return;
  }
  if (!window.location.pathname.startsWith("/auth/")) {
    window.location.assign(LOGIN_PATH);
  }
}

export async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const isFormData = typeof FormData !== "undefined" && init.body instanceof FormData;
  const headers = new Headers(init.headers);
  if (!isFormData && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    credentials: "include",
    headers,
  });
  if (!response.ok) {
    if (response.status === 401 && !isAuthEndpoint(path)) {
      handleUnauthenticated();
    }
    throw new Error(await readErrorMessage(response));
  }
  const envelope = (await response.json()) as ApiEnvelope<T>;
  return envelope.data;
}

export async function login(email: string, password: string): Promise<void> {
  await apiFetch<unknown>("/api/v1/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
}

export async function register(
  email: string,
  password: string,
  displayName: string,
): Promise<void> {
  await apiFetch<unknown>("/api/v1/auth/register", {
    method: "POST",
    body: JSON.stringify({ email, password, display_name: displayName }),
  });
}

export async function refreshSession(): Promise<void> {
  await apiFetch<unknown>("/api/v1/auth/refresh", { method: "POST" });
}

export async function logout(): Promise<void> {
  await apiFetch<unknown>("/api/v1/auth/logout", { method: "POST" });
}

export async function currentUser(): Promise<User> {
  return apiFetch<User>("/api/v1/me");
}

export async function scenarios(): Promise<Scenario[]> {
  return apiFetch<Scenario[]>("/api/v1/scenarios");
}

export async function scenario(scenarioId: string): Promise<Scenario> {
  return apiFetch<Scenario>(`/api/v1/scenarios/${encodeURIComponent(scenarioId)}`);
}

export async function scenarioPhrases(scenarioId: string): Promise<ScenarioPhrase[]> {
  return apiFetch<ScenarioPhrase[]>(`/api/v1/scenarios/${encodeURIComponent(scenarioId)}/phrases`);
}

export async function scenarioRubric(scenarioId: string): Promise<ScenarioRubric | null> {
  return apiFetch<ScenarioRubric | null>(
    `/api/v1/scenarios/${encodeURIComponent(scenarioId)}/rubric`,
  );
}

export type PracticeSessionConfig = {
  level: string;
  duration_sec: number;
  correction_mode: string;
  coach_voice: string;
  ai_role: string;
  user_role: string;
  learning_goals: string[];
};

export type CreateSessionResult = {
  session: PracticeSession;
  ws_url: string;
  client_session_token: string;
};

export function defaultSessionConfig(scenario: Scenario): PracticeSessionConfig {
  return {
    level: scenario.level,
    duration_sec: 600,
    correction_mode: "after_turn",
    coach_voice: "default_female",
    ai_role: scenario.ai_role,
    user_role: scenario.user_role,
    learning_goals: scenario.goals,
  };
}

export function buildSessionPayload(
  scenarioId: string,
  config: PracticeSessionConfig,
): Record<string, unknown> {
  return {
    scenario_id: scenarioId,
    level: config.level,
    duration_sec: config.duration_sec,
    correction_mode: config.correction_mode,
    coach_voice: config.coach_voice,
    ai_role: config.ai_role,
    user_role: config.user_role,
    learning_goals: config.learning_goals
      .map((goal) => goal.trim())
      .filter((goal) => goal.length > 0),
  };
}

export async function createSession(
  scenarioId: string,
  config: PracticeSessionConfig,
): Promise<CreateSessionResult> {
  return apiFetch("/api/v1/practice/sessions", {
    method: "POST",
    body: JSON.stringify(buildSessionPayload(scenarioId, config)),
  });
}

export async function endSession(sessionId: string): Promise<Report> {
  return apiFetch<Report>(`/api/v1/practice/sessions/${sessionId}/end`, { method: "PATCH" });
}

export async function sessionReport(sessionId: string): Promise<Report> {
  return apiFetch<Report>(`/api/v1/practice/sessions/${sessionId}/report`);
}

export async function sessionTurns(sessionId: string): Promise<Turn[]> {
  return apiFetch<Turn[]>(`/api/v1/practice/sessions/${sessionId}/turns`);
}

export async function sessionAudioAssets(sessionId: string): Promise<AudioAsset[]> {
  return apiFetch<AudioAsset[]>(`/api/v1/practice/sessions/${sessionId}/audio-assets`);
}

export async function uploadSessionAudio(
  sessionId: string,
  audio: Blob,
  durationSec: number,
): Promise<AudioAsset> {
  const form = new FormData();
  form.append("file", audio, "practice-turn.webm");
  form.append("duration_sec", String(durationSec));
  return apiFetch<AudioAsset>(`/api/v1/practice/sessions/${sessionId}/audio-assets`, {
    method: "POST",
    body: form,
  });
}

export async function history(): Promise<PracticeSession[]> {
  return apiFetch<PracticeSession[]>("/api/v1/history");
}

export async function recommendations(): Promise<Recommendations> {
  return apiFetch<Recommendations>("/api/v1/recommendations");
}

export async function refreshRecommendations(): Promise<Recommendations> {
  return apiFetch<Recommendations>("/api/v1/recommendations/refresh", { method: "POST" });
}

export async function learningPath(): Promise<LearningPathResponse> {
  return apiFetch<LearningPathResponse>("/api/v1/learning-path");
}

export async function dailyTasks(): Promise<DailyTaskItem[]> {
  return apiFetch<DailyTaskItem[]>("/api/v1/daily-tasks");
}

export async function mistakes(): Promise<MistakeItem[]> {
  return apiFetch<MistakeItem[]>("/api/v1/mistakes");
}

export async function vocabulary(): Promise<VocabularyItem[]> {
  return apiFetch<VocabularyItem[]>("/api/v1/vocabulary");
}

export function wsUrl(path: string, token?: string): string {
  const base = API_BASE.replace(/^http/, "ws");
  if (!token) {
    return `${base}${path}`;
  }
  return `${base}${path}?token=${encodeURIComponent(token)}`;
}

export function mediaUrl(url: string | null): string | null {
  if (!url) {
    return null;
  }
  if (/^https?:\/\//.test(url)) {
    return url;
  }
  return `${API_BASE}${url}`;
}
