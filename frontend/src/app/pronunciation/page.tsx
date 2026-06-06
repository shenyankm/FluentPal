"use client";

import { useState } from "react";
import { Activity, Gauge, Mic, PauseCircle, Send, Target, Timer } from "lucide-react";

import { AppShell, PageHeader } from "@/components/app-shell";
import { MetricCard } from "@/components/metric-card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Field, FieldDescription, FieldGroup, FieldLabel } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { useI18n } from "@/i18n";
import { apiFetch } from "@/lib/api";
import type { PronunciationAssessment } from "@/types/api";

const SOURCE_KEYS = {
  provider: "pronunciation.source.provider",
  provider_fallback: "pronunciation.source.provider_fallback",
  text: "pronunciation.source.text",
} as const;

export default function PronunciationPage() {
  const { t } = useI18n();
  const [text, setText] = useState("I am working on improving my spoken English.");
  const [audioAssetId, setAudioAssetId] = useState("");
  const [result, setResult] = useState<PronunciationAssessment | null>(null);

  function formatRatio(value: number | string | undefined): string {
    const ratio = Number(value);
    if (!Number.isFinite(ratio)) {
      return String(value ?? "");
    }
    return `${Math.round(ratio * 100)}%`;
  }

  async function assess() {
    const body: Record<string, unknown> = {
      text,
      reference_text: text,
      duration_sec: 5,
      pause_sec: 0.5,
    };
    if (audioAssetId.trim()) {
      body.audio_asset_id = audioAssetId.trim();
    }
    setResult(
      await apiFetch<PronunciationAssessment>("/api/v1/pronunciation/assess", {
        method: "POST",
        body: JSON.stringify(body),
      }),
    );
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
            <Field>
              <FieldLabel htmlFor="audio-asset">{t("pronunciation.audio.label")}</FieldLabel>
              <FieldDescription>{t("pronunciation.audio.helper")}</FieldDescription>
              <Input
                id="audio-asset"
                placeholder={t("pronunciation.audio.placeholder")}
                value={audioAssetId}
                onChange={(event) => setAudioAssetId(event.target.value)}
              />
            </Field>
            <Button onClick={() => void assess()}>
              <Send data-icon="inline-start" />
              {t("pronunciation.assess")}
            </Button>
          </FieldGroup>
        </CardContent>
      </Card>
      {result ? (
        <div className="flex flex-col gap-3">
          <div className="flex items-center gap-2">
            <span className="text-sm text-muted-foreground">
              {t("pronunciation.source.label")}:
            </span>
            <Badge variant={result.source === "provider" ? "default" : "secondary"}>
              {t(SOURCE_KEYS[result.source] ?? SOURCE_KEYS.text)}
            </Badge>
            {result.provider ? (
              <span className="text-xs text-muted-foreground">{result.provider}</span>
            ) : null}
          </div>
          <div className="grid gap-3 md:grid-cols-3 lg:grid-cols-6">
            <MetricCard
              label={t("pronunciation.metric.score.label")}
              value={String(result.score)}
              detail={t("pronunciation.metric.score.detail")}
              icon={Gauge}
              progress={result.score}
              animated
            />
            <MetricCard
              label={t("pronunciation.metric.pace.label")}
              value={String(result.speech_rate_wpm)}
              detail={t("pronunciation.metric.pace.detail")}
              icon={Timer}
              accent="accent"
              animated
            />
            <MetricCard
              label={t("pronunciation.metric.pause.label")}
              value={String(result.pause_ratio)}
              detail={t("pronunciation.metric.pause.detail")}
              icon={PauseCircle}
              accent="neutral"
              animated
            />
            <MetricCard
              label={t("pronunciation.metric.fillers.label")}
              value={String(result.filler_count)}
              detail={t("pronunciation.metric.fillers.detail")}
              icon={Mic}
              accent="correction"
              animated
            />
            <MetricCard
              label={t("pronunciation.metric.completeness.label")}
              value={String(result.completeness)}
              detail={t("pronunciation.metric.completeness.detail")}
              icon={Target}
              accent="accent"
              animated
            />
            <MetricCard
              label={t("pronunciation.metric.intelligibility.label")}
              value={String(result.intelligibility)}
              detail={t("pronunciation.metric.intelligibility.detail")}
              icon={Activity}
              accent="neutral"
              animated
            />
          </div>
        </div>
      ) : null}
    </AppShell>
  );
}
