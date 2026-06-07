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

export type ReportStatus = "pending" | "ready" | "failed";

export type GoalStatus = "completed" | "partial" | "missed";

export type RubricDimensionScore = {
  name: string;
  weight: number;
  score: number;
  description: string;
  evidence: string[];
};

export type GoalCompletion = {
  goal: string;
  status: GoalStatus;
  evidence: string[];
};

export type PhraseUsage = {
  text: string;
  translation: string;
  used: boolean;
  evidence: string;
};

export type Report = {
  id: string;
  session_id: string;
  status: ReportStatus;
  error?: string | null;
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
  rubric_id?: string | null;
  rubric_dimension_scores?: RubricDimensionScore[];
  goal_completions?: GoalCompletion[];
  phrase_usage?: PhraseUsage[];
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

export type LearningPathStep = {
  title?: string;
  label?: string;
  progress?: number;
  status?: string;
  [key: string]: unknown;
};

export type LearningPathItem = {
  id: string;
  title: string;
  current_step: number;
  plan: LearningPathStep[];
};

export type ReviewTaskItem = {
  id: string;
  title: string;
  status: string;
  task_type: string;
};

export type DailyTaskItem = {
  id: string;
  title: string;
  status: string;
  points: number;
};

export type LearningPathResponse = {
  learning_paths: LearningPathItem[];
  review_tasks: ReviewTaskItem[];
  daily_tasks: DailyTaskItem[];
};

export type MistakeItem = {
  id: string;
  category: string;
  original: string;
  corrected: string;
  note: string;
  status: string;
};

export type RecommendedScenario = {
  scenario_id: string | null;
  slug: string;
  title: string;
  level: string;
  reason: string;
};

export type PhraseDrill = {
  phrase: string;
  reason: string;
};

export type ReviewSuggestion = {
  kind: string;
  title: string;
  reason: string;
};

export type RecommendationSource = "evidence" | "onboarding" | "fallback";

export type Recommendation = {
  source: RecommendationSource;
  headline: string;
  evidence_signature: string;
  scenarios: RecommendedScenario[];
  phrase_drills: PhraseDrill[];
  review_tasks: ReviewSuggestion[];
};

export type VocabularyItem = {
  id: string;
  phrase: string;
  translation: string;
  example_sentence: string;
  mastery: number;
};
