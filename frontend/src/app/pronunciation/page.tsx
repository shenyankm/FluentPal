"use client";

import { useState } from "react";
import { AlertCircle, Gauge, Mic, PauseCircle, Send, Timer } from "lucide-react";

import { AppShell, PageHeader } from "@/components/app-shell";
import { MetricCard } from "@/components/metric-card";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Field, FieldDescription, FieldGroup, FieldLabel } from "@/components/ui/field";
import { Textarea } from "@/components/ui/textarea";
import { useI18n, type TranslationKey } from "@/i18n";
import { apiFetch } from "@/lib/api";

const ASSESS_ERROR_KEYS: Record<string, TranslationKey> = {
  audio_asset_not_found: "pronunciation.error.audioNotFound",
  audio_asset_session_mismatch: "pronunciation.error.audioMismatch",
};

function assessErrorKey(error: unknown): TranslationKey {
  if (error instanceof Error && error.message in ASSESS_ERROR_KEYS) {
    return ASSESS_ERROR_KEYS[error.message];
  }
  return "pronunciation.error.generic";
}

export default function PronunciationPage() {
  const { t } = useI18n();
  const [text, setText] = useState("I am working on improving my spoken English.");
  const [score, setScore] = useState<Record<string, number | string> | null>(null);
  const [errorKey, setErrorKey] = useState<TranslationKey | null>(null);
  const [assessing, setAssessing] = useState(false);

  function formatRatio(value: number | string | undefined): string {
    const ratio = Number(value);
    if (!Number.isFinite(ratio)) {
      return String(value ?? "");
    }
    return `${Math.round(ratio * 100)}%`;
  }

  async function assess() {
    setErrorKey(null);
    setAssessing(true);
    try {
      const result = await apiFetch<Record<string, number | string>>(
        "/api/v1/pronunciation/assess",
        {
          method: "POST",
          body: JSON.stringify({ text, reference_text: text, duration_sec: 5, pause_sec: 0.5 }),
        },
      );
      setScore(result);
    } catch (error) {
      setErrorKey(assessErrorKey(error));
    } finally {
      setAssessing(false);
    }
  }

  return (
    <AppShell>
      <PageHeader titleKey="pronunciation.title" descriptionKey="pronunciation.description" />
      <Card className="rounded-lg">
        <CardHeader>
          <CardTitle>{t("pronunciation.drill.title")}</CardTitle>
          <CardDescription>{t("pronunciation.drill.description")}</CardDescription>
        </CardHeader>
        <CardContent>
          <FieldGroup>
            <Field>
              <FieldLabel htmlFor="read-aloud">{t("pronunciation.drill.label")}</FieldLabel>
              <FieldDescription>{t("pronunciation.drill.helper")}</FieldDescription>
              <Textarea
                id="read-aloud"
                className="min-h-28"
                value={text}
                onChange={(event) => setText(event.target.value)}
              />
            </Field>
            <Button disabled={assessing} onClick={() => void assess()}>
              <Send data-icon="inline-start" />
              {t("pronunciation.assess")}
            </Button>
            {errorKey ? (
              <Alert variant="destructive">
                <AlertCircle />
                <AlertTitle>{t("pronunciation.error.title")}</AlertTitle>
                <AlertDescription>{t(errorKey)}</AlertDescription>
              </Alert>
            ) : null}
          </FieldGroup>
        </CardContent>
      </Card>
      {score ? (
        <div className="grid gap-3 md:grid-cols-4">
          <MetricCard
            label={t("pronunciation.metric.score.label")}
            value={String(score.score)}
            detail={t("pronunciation.metric.score.detail")}
            icon={Gauge}
            progress={Number(score.score)}
            animated
          />
          <MetricCard
            label={t("pronunciation.metric.pace.label")}
            value={String(score.speech_rate_wpm)}
            detail={t("pronunciation.metric.pace.detail")}
            icon={Timer}
            accent="accent"
            animated
          />
          <MetricCard
            label={t("pronunciation.metric.pause.label")}
            value={formatRatio(score.pause_ratio)}
            detail={t("pronunciation.metric.pause.detail")}
            icon={PauseCircle}
            accent="neutral"
            animated
          />
          <MetricCard
            label={t("pronunciation.metric.fillers.label")}
            value={String(score.filler_count)}
            detail={t("pronunciation.metric.fillers.detail")}
            icon={Mic}
            accent="correction"
            animated
          />
        </div>
      ) : null}
    </AppShell>
  );
}
