"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { ClipboardCheck, Languages, ListChecks, Star, Volume2 } from "lucide-react";

import { MetricCard } from "@/components/metric-card";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress, ProgressLabel } from "@/components/ui/progress";
import { ScrollArea } from "@/components/ui/scroll-area";
import { useI18n } from "@/i18n";
import type { TranslationKey } from "@/i18n";
import { mediaUrl, sessionAudioAssets, sessionReport, sessionTurns } from "@/lib/api";
import type { AudioAsset, GoalStatus, Report, Turn } from "@/types/api";

/**
 * Maps a goal completion status onto a localized label key and Badge variant so
 * the report can show, at a glance, which scenario goals were met.
 */
const GOAL_STATUS_META: Record<
  GoalStatus,
  { labelKey: TranslationKey; variant: "default" | "secondary" | "outline" }
> = {
  completed: { labelKey: "report.goals.status.completed", variant: "default" },
  partial: { labelKey: "report.goals.status.partial", variant: "secondary" },
  missed: { labelKey: "report.goals.status.missed", variant: "outline" },
};

const KNOWN_DIMENSIONS = [
  "fluency",
  "grammar",
  "interaction",
  "pronunciation",
  "task_completion",
  "vocabulary",
] as const;

const KNOWN_DIMENSION_SET = new Set<string>(KNOWN_DIMENSIONS);

/**
 * Turns an unknown snake_case dimension key into a humanized Title Case label
 * so future report dimensions never render as a raw key (e.g. "task_completion").
 */
export function humanizeDimensionKey(key: string): string {
  return key
    .split(/[_\s]+/)
    .filter(Boolean)
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
    .join(" ");
}

/**
 * Resolves a localized label for a report dimension key. Known dimensions use
 * the i18n catalog; unknown keys fall back to a humanized Title Case label.
 */
export function dimensionLabel(
  key: string,
  t: (key: TranslationKey, values?: Record<string, string | number>) => string,
): string {
  if (KNOWN_DIMENSION_SET.has(key)) {
    return t(`report.dimension.${key}` as TranslationKey);
  }
  return humanizeDimensionKey(key);
}

export function ReportView() {
  const params = useParams<{ sessionId: string }>();
  const { locale, t } = useI18n();
  const [report, setReport] = useState<Report | null>(null);
  const [turns, setTurns] = useState<Turn[]>([]);
  const [audioAssets, setAudioAssets] = useState<AudioAsset[]>([]);

  useEffect(() => {
    if (params.sessionId === "demo-session") {
      setReport({
        id: "demo-report",
        session_id: "demo-session",
        status: "ready",
        overall_score: 78,
        cefr_estimate: "B1",
        dimension_scores: {
          pronunciation: 76,
          fluency: 74,
          grammar: 79,
          vocabulary: 80,
          interaction: 82,
        },
        summary_zh: "本次练习完成了主要表达任务，需要减少停顿并提升表达自然度。",
        summary_en: "You completed the main task and can improve natural phrasing.",
        strengths: ["Clear intent", "Good interaction"],
        weaknesses: ["Grammar slips", "Hesitation"],
        top_corrections: [],
        recommended_phrases: ["Let me give you a concrete example."],
        next_actions: ["Review corrected sentences"],
      });
      return;
    }
    let active = true;
    let timer: ReturnType<typeof setTimeout> | undefined;

    const poll = () => {
      sessionReport(params.sessionId)
        .then((next) => {
          if (!active) {
            return;
          }
          setReport(next);
          if (next.status === "pending") {
            timer = setTimeout(poll, 3000);
          }
        })
        .catch(() => undefined);
    };

    poll();
    sessionTurns(params.sessionId)
      .then(setTurns)
      .catch(() => undefined);
    sessionAudioAssets(params.sessionId)
      .then(setAudioAssets)
      .catch(() => undefined);

    return () => {
      active = false;
      if (timer) {
        clearTimeout(timer);
      }
    };
  }, [params.sessionId]);

  if (!report) {
    return (
      <Card className="rounded-lg">
        <CardContent>{t("report.loading")}</CardContent>
      </Card>
    );
  }

  if (report.status === "pending") {
    return (
      <Card className="rounded-lg">
        <CardHeader>
          <CardTitle>{t("report.pending.title")}</CardTitle>
          <CardDescription>{t("report.pending.description")}</CardDescription>
        </CardHeader>
        <CardContent>{t("report.loading")}</CardContent>
      </Card>
    );
  }

  if (report.status === "failed") {
    return (
      <Card className="rounded-lg">
        <CardHeader>
          <CardTitle>{t("report.failed.title")}</CardTitle>
          <CardDescription>{t("report.failed.description")}</CardDescription>
        </CardHeader>
        {report.error ? (
          <CardContent className="text-sm text-muted-foreground">{report.error}</CardContent>
        ) : null}
      </Card>
    );
  }

  const summary =
    locale === "zh-CN"
      ? report.summary_zh || report.summary_en
      : report.summary_en || report.summary_zh;
  const rubricDimensions = report.rubric_dimension_scores ?? [];
  const goalCompletions = report.goal_completions ?? [];
  const phraseUsage = report.phrase_usage ?? [];
  const speakerLabels: Record<string, string> = {
    ai: t("practiceRoom.speaker.ai"),
    system: t("practiceRoom.speaker.system"),
    user: t("practiceRoom.speaker.user"),
  };

  return (
    <div className="flex flex-col gap-4">
      <div className="grid gap-3 md:grid-cols-4">
        <MetricCard
          label={t("report.metric.overall.label")}
          value={String(report.overall_score)}
          detail={t("report.metric.overall.detail")}
          icon={Star}
          progress={report.overall_score}
          animated
        />
        <MetricCard
          label={t("report.metric.cefr.label")}
          value={report.cefr_estimate}
          detail={t("report.metric.cefr.detail")}
          icon={Languages}
          accent="accent"
        />
        <MetricCard
          label={t("report.metric.strengths.label")}
          value={String(report.strengths.length)}
          detail={t("report.metric.strengths.detail")}
          icon={ClipboardCheck}
          animated
        />
        <MetricCard
          label={t("report.metric.nextTasks.label")}
          value={String(report.next_actions.length)}
          detail={t("report.metric.nextTasks.detail")}
          icon={ListChecks}
          accent="neutral"
          animated
        />
      </div>
      <Card className="rounded-lg">
        <CardHeader>
          <CardTitle>{t("report.summary.title")}</CardTitle>
          <CardDescription>
            {t("report.summary.description", { cefr: report.cefr_estimate })}
          </CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col gap-2 text-muted-foreground">
          <p>{summary}</p>
        </CardContent>
      </Card>
      <div className="grid gap-4 md:grid-cols-2">
        <Card className="rounded-lg">
          <CardHeader>
            <CardTitle>{t("report.dimension.title")}</CardTitle>
            <CardDescription>{t("report.dimension.description")}</CardDescription>
          </CardHeader>
          <CardContent className="flex flex-col gap-4">
            {Object.entries(report.dimension_scores).map(([key, value]) => (
              <Progress key={key} value={Math.min(100, value)}>
                <ProgressLabel>{dimensionLabel(key, t)}</ProgressLabel>
                <span className="ml-auto text-sm text-muted-foreground tabular-nums">{value}</span>
              </Progress>
            ))}
          </CardContent>
        </Card>
        <Card className="rounded-lg">
          <CardHeader>
            <CardTitle>{t("report.phrases.title")}</CardTitle>
            <CardDescription>{t("report.phrases.description")}</CardDescription>
          </CardHeader>
          <CardContent>
            <ul className="flex flex-col gap-2 text-sm">
              {report.recommended_phrases.map((phrase) => (
                <li key={phrase} className="rounded-lg border bg-accent/20 p-3">
                  {phrase}
                </li>
              ))}
            </ul>
          </CardContent>
        </Card>
      </div>
      {rubricDimensions.length ? (
        <Card className="rounded-lg" data-testid="rubric-dimensions">
          <CardHeader>
            <CardTitle>{t("report.rubric.title")}</CardTitle>
            <CardDescription>{t("report.rubric.description")}</CardDescription>
          </CardHeader>
          <CardContent className="flex flex-col gap-4">
            {rubricDimensions.map((dimension) => (
              <div key={dimension.name} className="flex flex-col gap-1">
                <Progress value={Math.min(100, dimension.score)}>
                  <ProgressLabel>{dimensionLabel(dimension.name, t)}</ProgressLabel>
                  <span className="ml-auto text-sm text-muted-foreground tabular-nums">
                    {dimension.score} · {t("report.rubric.weight", { weight: dimension.weight })}
                  </span>
                </Progress>
                {dimension.evidence.length ? (
                  <p className="text-xs text-muted-foreground">
                    {t("report.rubric.evidence")}: {dimension.evidence.join("; ")}
                  </p>
                ) : null}
              </div>
            ))}
          </CardContent>
        </Card>
      ) : null}
      <Card className="rounded-lg" data-testid="goal-completions">
        <CardHeader>
          <CardTitle>{t("report.goals.title")}</CardTitle>
          <CardDescription>{t("report.goals.description")}</CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col gap-2">
          {goalCompletions.length ? (
            goalCompletions.map((goal) => {
              const meta = GOAL_STATUS_META[goal.status];
              return (
                <div key={goal.goal} className="rounded-lg border p-3">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-sm">{goal.goal}</span>
                    <Badge variant={meta.variant}>{t(meta.labelKey)}</Badge>
                  </div>
                  {goal.evidence.length ? (
                    <p className="mt-1 text-xs text-muted-foreground">
                      {goal.evidence.join(" · ")}
                    </p>
                  ) : null}
                </div>
              );
            })
          ) : (
            <p className="text-sm text-muted-foreground">{t("report.goals.empty")}</p>
          )}
        </CardContent>
      </Card>
      {phraseUsage.length ? (
        <Card className="rounded-lg" data-testid="phrase-usage">
          <CardHeader>
            <CardTitle>{t("report.phrases.usage.title")}</CardTitle>
            <CardDescription>{t("report.phrases.usage.description")}</CardDescription>
          </CardHeader>
          <CardContent className="flex flex-col gap-2">
            {phraseUsage.map((phrase) => (
              <div
                key={phrase.text}
                className="flex items-center justify-between gap-2 rounded-lg border p-3"
              >
                <span className="text-sm">{phrase.text}</span>
                <Badge variant={phrase.used ? "default" : "outline"}>
                  {phrase.used ? t("report.phrases.usage.used") : t("report.phrases.usage.unused")}
                </Badge>
              </div>
            ))}
          </CardContent>
        </Card>
      ) : null}
      <Card className="rounded-lg">
        <CardHeader>
          <CardTitle>{t("report.transcript.title")}</CardTitle>
          <CardDescription>{t("report.transcript.description")}</CardDescription>
        </CardHeader>
        <CardContent>
          <ScrollArea className="max-h-72">
            <div className="flex flex-col gap-2 pr-3">
              {turns.map((turn) => (
                <p key={turn.id} className="rounded-lg bg-muted p-3 text-sm">
                  <Badge variant="outline" className="mr-2">
                    {speakerLabels[turn.speaker] ?? turn.speaker}
                  </Badge>
                  {turn.text}
                </p>
              ))}
              {!turns.length ? (
                <p className="text-sm text-muted-foreground">{t("report.transcript.empty")}</p>
              ) : null}
            </div>
          </ScrollArea>
        </CardContent>
      </Card>
      <Card className="rounded-lg">
        <CardHeader>
          <CardTitle>{t("report.recordings.title")}</CardTitle>
          <CardDescription>{t("report.recordings.description")}</CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col gap-3">
          {audioAssets.map((asset) => {
            const src = mediaUrl(asset.signed_url);
            return (
              <div key={asset.id} className="rounded-lg border p-3">
                <p className="flex items-center gap-2 text-sm text-muted-foreground">
                  <Volume2 />
                  {asset.mime_type} ·{" "}
                  {asset.duration_sec
                    ? `${asset.duration_sec.toFixed(1)}s`
                    : t("report.recordings.durationPending")}{" "}
                  · {asset.storage_provider}
                </p>
                {src ? <audio className="mt-2 w-full" controls src={src} /> : null}
              </div>
            );
          })}
          {!audioAssets.length ? (
            <p className="text-sm text-muted-foreground">{t("report.recordings.empty")}</p>
          ) : null}
        </CardContent>
      </Card>
    </div>
  );
}
