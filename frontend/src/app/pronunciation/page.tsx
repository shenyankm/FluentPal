"use client";

import { useState } from "react";
import { Gauge, Mic, PauseCircle, Send, Timer } from "lucide-react";

import { AppShell, PageHeader } from "@/components/app-shell";
import { MetricCard } from "@/components/metric-card";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Field, FieldDescription, FieldGroup, FieldLabel } from "@/components/ui/field";
import { Textarea } from "@/components/ui/textarea";
import { useI18n } from "@/i18n";
import { apiFetch } from "@/lib/api";

export default function PronunciationPage() {
  const { t } = useI18n();
  const [text, setText] = useState("I am working on improving my spoken English.");
  const [score, setScore] = useState<Record<string, number | string> | null>(null);

  function formatRatio(value: number | string | undefined): string {
    const ratio = Number(value);
    if (!Number.isFinite(ratio)) {
      return String(value ?? "");
    }
    return `${Math.round(ratio * 100)}%`;
  }

  async function assess() {
    setScore(
      await apiFetch("/api/v1/pronunciation/assess", {
        method: "POST",
        body: JSON.stringify({ text, reference_text: text, duration_sec: 5, pause_sec: 0.5 }),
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
            <Button onClick={() => void assess()}>
              <Send data-icon="inline-start" />
              {t("pronunciation.assess")}
            </Button>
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
