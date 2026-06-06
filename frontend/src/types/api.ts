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

export type ScenarioPhrase = {
  id: string;
  scenario_id: string;
  text: string;
  translation: string;
  usage_note: string;
  tags: string[];
};

export type ScenarioRubric = {
  id: string;
  title: string;
  description: string;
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

export type PronunciationAssessment = {
  id: string;
  user_id: string;
  session_id: string | null;
  audio_asset_id: string | null;
  source: "provider" | "provider_fallback" | "text";
  provider: string | null;
  text: string;
  reference_text: string | null;
  speech_rate_wpm: number;
  pause_ratio: number;
  filler_count: number;
  repetition_count: number;
  completeness: number;
  intelligibility: number;
  score: number;
  feedback: Record<string, string>;
  created_at: string;
};
