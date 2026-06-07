export type ApiEnvelope<T> = {
  code: number;
  message: string;
  data: T;
  trace_id?: string | null;
};

export type User = {
  id: string;
  email: string;
  display_name: string;
  role: string;
  status: string;
};

export type Scenario = {
  id: string;
  category_id: string | null;
  slug: string;
  title: string;
  description: string;
  level: string;
  ai_role: string;
  user_role: string;
  goals: string[];
  opening_message: string;
  is_active: boolean;
};

export type PracticeSession = {
  id: string;
  user_id: string;
  scenario_id: string | null;
  status: string;
  level: string;
  duration_sec: number;
  correction_mode: string;
  coach_voice: string;
  ai_role: string;
  user_role: string;
  learning_goals: string[];
  created_at: string;
  started_at: string | null;
  ended_at: string | null;
};

export type Correction = {
  id: string;
  session_id: string;
  turn_id: string | null;
  error_type: string;
  severity: number;
  original: string;
  corrected: string;
  better_expression: string;
  explanation_zh: string;
  practice_sentence: string;
  should_interrupt: boolean;
  status: string;
};

export type Report = {
  id: string;
  session_id: string;
  overall_score: number;
  cefr_estimate: string;
  dimension_scores: Record<string, number>;
  summary_zh: string;
  summary_en: string;
  strengths: string[];
  weaknesses: string[];
  top_corrections: Record<string, unknown>[];
  recommended_phrases: string[];
  next_actions: string[];
};

export type Turn = {
  id: string;
  session_id: string;
  turn_index: number;
  speaker: string;
  text: string;
  latency_ms: number | null;
  created_at: string;
};

export type RecommendationItem = {
  key: string;
  kind: "scenario" | "phrase_drill" | "review_task" | string;
  title: string;
  reason: string;
  priority: number;
  scenario_id?: string | null;
  scenario_slug?: string | null;
  phrase?: string | null;
  [extra: string]: unknown;
};

export type Recommendations = {
  source: string;
  signals: Record<string, number>;
  items: RecommendationItem[];
  generated_at: string | null;
};

export type AudioAsset = {
  id: string;
  user_id: string;
  session_id: string | null;
  storage_provider: string;
  object_key: string;
  signed_url: string | null;
  duration_sec: number | null;
  mime_type: string;
  created_at: string;
};
