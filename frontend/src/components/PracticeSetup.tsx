"use client";

import { useEffect, useMemo, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { Play, Settings2 } from "lucide-react";

import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Field, FieldDescription, FieldGroup, FieldLabel } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectGroup,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { useI18n, type TranslationKey } from "@/i18n";
import { buildSessionPayload, createSession, defaultSessionConfig, scenarios } from "@/lib/api";
import type { Scenario } from "@/types/api";

const LEVELS = ["A1", "A2", "B1", "B2", "C1", "C2"] as const;
const DURATIONS = [300, 600, 900, 1200] as const;
const CORRECTION_MODES: [string, TranslationKey][] = [
  ["off", "settings.mode.off"],
  ["live_light", "settings.mode.liveLight"],
  ["after_turn", "settings.mode.afterTurn"],
  ["after_session", "settings.mode.afterSession"],
];
const COACH_VOICES: [string, TranslationKey][] = [
  ["default_female", "practiceSetup.voice.defaultFemale"],
  ["default_male", "practiceSetup.voice.defaultMale"],
  ["warm_female", "practiceSetup.voice.warmFemale"],
  ["energetic_male", "practiceSetup.voice.energeticMale"],
];

type SetupError = { message: string } | { key: TranslationKey };

function toError(err: unknown): SetupError {
  return err instanceof Error ? { message: err.message } : { key: "practiceSetup.error.create" };
}

export function PracticeSetup() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const requestedScenario = searchParams.get("scenario");
  const { t } = useI18n();

  const fallbackScenarios = useMemo<Scenario[]>(
    () => [
      {
        id: "demo",
        category_id: null,
        slug: "behavioral-interview",
        title: t("scenarios.demo.title"),
        description: t("scenarios.demo.description"),
        level: "B1",
        ai_role: "HR interviewer",
        user_role: "candidate",
        goals: [
          t("scenarios.demo.goal.questions"),
          t("scenarios.demo.goal.star"),
          t("scenarios.demo.goal.errors"),
        ],
        opening_message: "Tell me about a time you solved a difficult problem.",
        is_active: true,
      },
    ],
    [t],
  );

  const [items, setItems] = useState<Scenario[] | null>(null);
  const [loadError, setLoadError] = useState<SetupError | null>(null);
  const [scenarioId, setScenarioId] = useState<string>("");
  const [level, setLevel] = useState("B1");
  const [durationSec, setDurationSec] = useState(600);
  const [correctionMode, setCorrectionMode] = useState("after_turn");
  const [coachVoice, setCoachVoice] = useState("default_female");
  const [userRole, setUserRole] = useState("");
  const [aiRole, setAiRole] = useState("");
  const [goalsText, setGoalsText] = useState("");
  const [submitError, setSubmitError] = useState<SetupError | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const displayItems = items ?? fallbackScenarios;
  const usingFallback = items === null;

  const scenarioLabel = (value: string | null) =>
    displayItems.find((scenario) => scenario.id === value)?.title ?? value ?? "";
  const durationLabel = (value: string | null) =>
    value ? t("practiceSetup.duration.minutes", { count: Number(value) / 60 }) : "";
  const correctionLabel = (value: string | null) => {
    const match = CORRECTION_MODES.find(([mode]) => mode === value);
    return match ? t(match[1]) : (value ?? "");
  };
  const voiceLabel = (value: string | null) => {
    const match = COACH_VOICES.find(([voice]) => voice === value);
    return match ? t(match[1]) : (value ?? "");
  };

  function applyDefaults(scenario: Scenario) {
    const config = defaultSessionConfig(scenario);
    setScenarioId(scenario.id);
    setLevel(config.level);
    setDurationSec(config.duration_sec);
    setCorrectionMode(config.correction_mode);
    setCoachVoice(config.coach_voice);
    setUserRole(config.user_role);
    setAiRole(config.ai_role);
    setGoalsText(config.learning_goals.join("\n"));
  }

  useEffect(() => {
    scenarios()
      .then((list) => {
        setItems(list);
        if (list.length > 0) {
          const deepLinked = requestedScenario
            ? list.find(
                (scenario) =>
                  scenario.id === requestedScenario || scenario.slug === requestedScenario,
              )
            : undefined;
          applyDefaults(deepLinked ?? list[0]);
        }
      })
      .catch((err) => setLoadError(toError(err)));
  }, [requestedScenario]);

  // Seed the form from the demo fallback until the API responds.
  useEffect(() => {
    if (!scenarioId && fallbackScenarios.length > 0) {
      applyDefaults(fallbackScenarios[0]);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  function selectScenario(id: string) {
    const selected = displayItems.find((scenario) => scenario.id === id);
    setScenarioId(id);
    setSubmitError(null);
    if (!selected) {
      return;
    }
    const config = defaultSessionConfig(selected);
    setLevel(config.level);
    setUserRole(config.user_role);
    setAiRole(config.ai_role);
    setGoalsText(config.learning_goals.join("\n"));
  }

  function goals(): string[] {
    return goalsText
      .split("\n")
      .map((goal) => goal.trim())
      .filter((goal) => goal.length > 0);
  }

  function validate(): TranslationKey | null {
    if (!scenarioId) {
      return "practiceSetup.error.scenarioRequired";
    }
    if (!userRole.trim()) {
      return "practiceSetup.error.roleRequired";
    }
    if (durationSec <= 0) {
      return "practiceSetup.error.durationRequired";
    }
    if (goals().length === 0) {
      return "practiceSetup.error.goalsRequired";
    }
    return null;
  }

  async function start() {
    const validationKey = validate();
    if (validationKey) {
      setSubmitError({ key: validationKey });
      return;
    }
    setSubmitError(null);

    // Preserve the demo fallback when the API is unavailable.
    if (usingFallback || scenarioId === "demo") {
      router.push("/practice/demo-session");
      return;
    }

    setSubmitting(true);
    try {
      const data = await createSession(scenarioId, {
        level,
        duration_sec: durationSec,
        correction_mode: correctionMode,
        coach_voice: coachVoice,
        ai_role: aiRole.trim() || "English coach",
        user_role: userRole.trim(),
        learning_goals: goals(),
      });
      router.push(`/practice/${data.session.id}`);
    } catch (err) {
      setSubmitError(toError(err));
      setSubmitting(false);
    }
  }

  const loadErrorMessage = loadError
    ? "message" in loadError
      ? loadError.message
      : t(loadError.key)
    : null;
  const submitErrorMessage = submitError
    ? "message" in submitError
      ? submitError.message
      : t(submitError.key)
    : null;
  const previewPayload = scenarioId
    ? buildSessionPayload(scenarioId, {
        level,
        duration_sec: durationSec,
        correction_mode: correctionMode,
        coach_voice: coachVoice,
        ai_role: aiRole.trim() || "English coach",
        user_role: userRole.trim(),
        learning_goals: goals(),
      })
    : null;

  return (
    <div className="flex flex-col gap-4">
      {loadErrorMessage ? (
        <Alert>
          <Settings2 />
          <AlertDescription>{loadErrorMessage}</AlertDescription>
        </Alert>
      ) : null}
      <Card className="rounded-lg">
        <CardHeader>
          <CardTitle>{t("practiceSetup.configureTitle")}</CardTitle>
          <CardDescription>{t("practiceSetup.configureDescription")}</CardDescription>
        </CardHeader>
        <CardContent>
          <FieldGroup>
            <Field>
              <FieldLabel htmlFor="setup-scenario">{t("practiceSetup.field.scenario")}</FieldLabel>
              <Select value={scenarioId} onValueChange={(value) => value && selectScenario(value)}>
                <SelectTrigger
                  id="setup-scenario"
                  className="w-full"
                  aria-label={t("practiceSetup.field.scenario")}
                >
                  <SelectValue>{scenarioLabel}</SelectValue>
                </SelectTrigger>
                <SelectContent>
                  <SelectGroup>
                    {displayItems.map((scenario) => (
                      <SelectItem key={scenario.id} value={scenario.id}>
                        {scenario.title}
                      </SelectItem>
                    ))}
                  </SelectGroup>
                </SelectContent>
              </Select>
            </Field>
            <Field>
              <FieldLabel htmlFor="setup-user-role">{t("practiceSetup.field.userRole")}</FieldLabel>
              <Input
                id="setup-user-role"
                value={userRole}
                onChange={(event) => setUserRole(event.target.value)}
              />
            </Field>
            <Field>
              <FieldLabel htmlFor="setup-ai-role">{t("practiceSetup.field.aiRole")}</FieldLabel>
              <Input
                id="setup-ai-role"
                value={aiRole}
                onChange={(event) => setAiRole(event.target.value)}
              />
            </Field>
            <Field>
              <FieldLabel htmlFor="setup-level">{t("practiceSetup.field.level")}</FieldLabel>
              <Select value={level} onValueChange={(value) => value && setLevel(value)}>
                <SelectTrigger
                  id="setup-level"
                  className="w-full"
                  aria-label={t("practiceSetup.field.level")}
                >
                  <SelectValue>{(value: string | null) => value ?? ""}</SelectValue>
                </SelectTrigger>
                <SelectContent>
                  <SelectGroup>
                    {LEVELS.map((value) => (
                      <SelectItem key={value} value={value}>
                        {value}
                      </SelectItem>
                    ))}
                  </SelectGroup>
                </SelectContent>
              </Select>
            </Field>
            <Field>
              <FieldLabel htmlFor="setup-duration">{t("practiceSetup.field.duration")}</FieldLabel>
              <Select
                value={String(durationSec)}
                onValueChange={(value) => value && setDurationSec(Number(value))}
              >
                <SelectTrigger
                  id="setup-duration"
                  className="w-full"
                  aria-label={t("practiceSetup.field.duration")}
                >
                  <SelectValue>{durationLabel}</SelectValue>
                </SelectTrigger>
                <SelectContent>
                  <SelectGroup>
                    {DURATIONS.map((value) => (
                      <SelectItem key={value} value={String(value)}>
                        {t("practiceSetup.duration.minutes", { count: value / 60 })}
                      </SelectItem>
                    ))}
                  </SelectGroup>
                </SelectContent>
              </Select>
            </Field>
            <Field>
              <FieldLabel htmlFor="setup-correction">
                {t("practiceSetup.field.correction")}
              </FieldLabel>
              <Select
                value={correctionMode}
                onValueChange={(value) => value && setCorrectionMode(value)}
              >
                <SelectTrigger
                  id="setup-correction"
                  className="w-full"
                  aria-label={t("practiceSetup.field.correction")}
                >
                  <SelectValue>{correctionLabel}</SelectValue>
                </SelectTrigger>
                <SelectContent>
                  <SelectGroup>
                    {CORRECTION_MODES.map(([value, labelKey]) => (
                      <SelectItem key={value} value={value}>
                        {t(labelKey)}
                      </SelectItem>
                    ))}
                  </SelectGroup>
                </SelectContent>
              </Select>
            </Field>
            <Field>
              <FieldLabel htmlFor="setup-voice">{t("practiceSetup.field.voice")}</FieldLabel>
              <Select value={coachVoice} onValueChange={(value) => value && setCoachVoice(value)}>
                <SelectTrigger
                  id="setup-voice"
                  className="w-full"
                  aria-label={t("practiceSetup.field.voice")}
                >
                  <SelectValue>{voiceLabel}</SelectValue>
                </SelectTrigger>
                <SelectContent>
                  <SelectGroup>
                    {COACH_VOICES.map(([value, labelKey]) => (
                      <SelectItem key={value} value={value}>
                        {t(labelKey)}
                      </SelectItem>
                    ))}
                  </SelectGroup>
                </SelectContent>
              </Select>
            </Field>
            <Field>
              <FieldLabel htmlFor="setup-goals">{t("practiceSetup.field.goals")}</FieldLabel>
              <FieldDescription>{t("practiceSetup.field.goalsHelper")}</FieldDescription>
              <Textarea
                id="setup-goals"
                value={goalsText}
                onChange={(event) => setGoalsText(event.target.value)}
                className="min-h-28"
              />
            </Field>
            {submitErrorMessage ? (
              <Alert variant="destructive">
                <AlertDescription>{submitErrorMessage}</AlertDescription>
              </Alert>
            ) : null}
            <Button onClick={() => void start()} disabled={submitting}>
              <Play data-icon="inline-start" />
              {t("practiceSetup.start")}
            </Button>
          </FieldGroup>
        </CardContent>
      </Card>
      {previewPayload ? (
        <span className="sr-only" data-testid="setup-payload">
          {JSON.stringify(previewPayload)}
        </span>
      ) : null}
    </div>
  );
}
