"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { BookOpen, CheckCircle2, Flame, Mic, Play, TrendingUp } from "lucide-react";

import { AppShell, PageHeader } from "@/components/app-shell";
import { MetricCard } from "@/components/metric-card";
import { Badge } from "@/components/ui/badge";
import { BorderBeam } from "@/components/ui/border-beam";
import { Button } from "@/components/ui/button";
import { Card, CardAction, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress, ProgressLabel } from "@/components/ui/progress";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { useI18n } from "@/i18n";
import { getDailyTasks, getLearningPath, getMistakes, history, sessionReport } from "@/lib/api";
import type { DailyTaskItem, LearningPathResponse, MistakeItem, PracticeSession, Report } from "@/types/api";

type PlanStep = { title?: string; step?: number; status?: string };
type DimensionScores = Record<string, number>;

function toPlanStep(value: unknown, index: number): PlanStep {
  if (value && typeof value === "object") {
    return value as PlanStep;
  }
  return { step: index + 1, status: "active" };
}

function todayMinutes(sessions: PracticeSession[]): number {
  const start = new Date();
  start.setHours(0, 0, 0, 0);
  const totalSec = sessions
    .filter((session) => session.status === "ended" && session.ended_at && new Date(session.ended_at) >= start)
    .reduce((sum, session) => sum + session.duration_sec, 0);
  return Math.round(totalSec / 60);
}

export default function DashboardPage() {
  const { t } = useI18n();
  const [sessions, setSessions] = useState<PracticeSession[] | null>(null);
  const [learningPath, setLearningPath] = useState<LearningPathResponse | null>(null);
  const [dailyTasks, setDailyTasks] = useState<DailyTaskItem[] | null>(null);
  const [mistakes, setMistakes] = useState<MistakeItem[] | null>(null);
  const [latestReport, setLatestReport] = useState<Report | null>(null);
  const [trendScores, setTrendScores] = useState<number[] | null>(null);

  useEffect(() => {
    history().then(setSessions).catch(() => setSessions([]));
    getLearningPath().then(setLearningPath).catch(() => setLearningPath({ learning_paths: [], review_tasks: [], daily_tasks: [] }));
    getDailyTasks().then(setDailyTasks).catch(() => setDailyTasks([]));
    getMistakes().then(setMistakes).catch(() => setMistakes([]));
  }, []);

  useEffect(() => {
    if (sessions === null) {
      return;
    }
    const ended = sessions.find((session) => session.status === "ended");
    if (!ended) {
      setLatestReport(null);
      setTrendScores([]);
      return;
    }
    let cancelled = false;
    sessionReport(ended.id)
      .then((report) => {
        if (!cancelled) {
          setLatestReport(report);
        }
      })
      .catch(() => {
        if (!cancelled) {
          setLatestReport(null);
        }
      });
    const recent = sessions.filter((session) => session.status === "ended").slice(0, 7);
    Promise.all(
      recent.map((session) =>
        sessionReport(session.id)
          .then((report) => report.overall_score)
          .catch(() => null),
      ),
    ).then((scores) => {
      if (cancelled) {
        return;
      }
      const filtered = scores.filter((score): score is number => score !== null);
      setTrendScores(filtered);
    });
    return () => {
      cancelled = true;
    };
  }, [sessions]);

  const todayValue = useMemo(() => (sessions ? todayMinutes(sessions) : null), [sessions]);
  const pendingTaskCount = useMemo(() => (dailyTasks ? dailyTasks.filter((task) => task.status === "pending").length : null), [dailyTasks]);
  const activePath = learningPath?.learning_paths[0];
  const planSteps = useMemo(() => (activePath ? activePath.plan.map((step, index) => toPlanStep(step, index)) : []), [activePath]);
  const pathTotal = planSteps.length;
  const pathProgress = useMemo(() => {
    if (!activePath || !pathTotal) {
      return null;
    }
    return Math.round((activePath.current_step / pathTotal) * 100);
  }, [activePath, pathTotal]);

  const reviewQueue = useMemo(() => {
    const fromTasks = learningPath?.review_tasks.slice(0, 3).map((task) => task.title) ?? [];
    if (fromTasks.length) {
      return fromTasks;
    }
    return (mistakes ?? []).slice(0, 3).map((mistake) => mistake.corrected);
  }, [learningPath, mistakes]);

  const dimensionScores: DimensionScores = latestReport?.dimension_scores ?? {};
  const dimensionKeys = ["fluency", "grammar", "vocabulary"] as const;

  const isLoading = sessions === null || learningPath === null || dailyTasks === null || mistakes === null;

  return (
    <AppShell>
      <PageHeader
        titleKey="dashboard.title"
        descriptionKey="dashboard.description"
        action={
          <Button nativeButton={false} render={<Link href="/scenarios" />}>
            <Play data-icon="inline-start" />
            {t("dashboard.startPractice")}
          </Button>
        }
      />
      {isLoading ? (
        <Card className="rounded-lg">
          <CardContent className="py-6 text-sm text-muted-foreground">{t("dashboard.loading")}</CardContent>
        </Card>
      ) : null}
      <div className="grid gap-3 md:grid-cols-4">
        <MetricCard
          label={t("dashboard.metrics.today.label")}
          value={todayValue === null ? "—" : todayValue === 0 ? t("dashboard.metric.today.empty") : `${todayValue}m`}
          detail={t("dashboard.metrics.today.detail")}
          icon={Mic}
          progress={todayValue === null ? 0 : Math.min(100, (todayValue / 20) * 100)}
          animated
        />
        <MetricCard
          label={t("dashboard.metrics.score.label")}
          value={latestReport ? String(latestReport.overall_score) : "—"}
          detail={latestReport ? t("dashboard.metrics.score.detail") : t("dashboard.metric.score.empty")}
          icon={TrendingUp}
          progress={latestReport ? latestReport.overall_score : 0}
          animated
        />
        <MetricCard
          label={t("dashboard.metrics.tasks.label")}
          value={pendingTaskCount === null ? "—" : String(pendingTaskCount)}
          detail={t("dashboard.metrics.tasks.detail")}
          icon={CheckCircle2}
          accent="correction"
          animated
        />
        <MetricCard
          label={t("dashboard.metrics.streak.label")}
          value="—"
          detail={t("dashboard.metrics.streak.detail")}
          icon={Flame}
          accent="accent"
          animated
        />
      </div>
      <div className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_380px]">
        <Tabs defaultValue="path" className="min-w-0">
          <TabsList>
            <TabsTrigger value="path">{t("dashboard.tabs.path")}</TabsTrigger>
            <TabsTrigger value="trend">{t("dashboard.tabs.trend")}</TabsTrigger>
            <TabsTrigger value="review">{t("dashboard.tabs.review")}</TabsTrigger>
          </TabsList>
          <TabsContent value="path">
            <Card className="relative rounded-lg">
              <BorderBeam size={180} duration={12} colorFrom="#22d3ee" colorTo="#0f766e" />
              <CardHeader>
                <CardTitle>{activePath ? activePath.title : t("dashboard.path.title")}</CardTitle>
                <CardDescription>{t("dashboard.path.description")}</CardDescription>
                <CardAction>
                  <Badge>B1</Badge>
                </CardAction>
              </CardHeader>
              <CardContent className="grid gap-3 md:grid-cols-3">
                {planSteps.length ? (
                  planSteps.map((step, index) => {
                    const title = step.title ?? `${t("dashboard.tabs.path")} ${step.step ?? index + 1}`;
                    const value = pathTotal ? Math.max(0, Math.min(100, Math.round(((index + 1) / pathTotal) * 100))) : 0;
                    return (
                      <div key={`${title}-${index}`} className="rounded-lg border bg-muted/35 p-3">
                        <p className="text-sm font-medium">{title}</p>
                        <Progress value={value}>
                          <span className="ml-auto text-sm text-muted-foreground tabular-nums">{value}%</span>
                        </Progress>
                      </div>
                    );
                  })
                ) : (
                  <div className="rounded-lg border bg-muted/35 p-4 md:col-span-3">
                    <p className="text-sm font-medium">{t("dashboard.path.empty.title")}</p>
                    <Button className="mt-3" nativeButton={false} render={<Link href="/scenarios" />}>
                      {t("dashboard.path.empty.cta")}
                    </Button>
                  </div>
                )}
              </CardContent>
            </Card>
          </TabsContent>
          <TabsContent value="trend">
            <Card className="rounded-lg">
              <CardHeader>
                <CardTitle>{t("dashboard.trend.title")}</CardTitle>
                <CardDescription>{t("dashboard.trend.description")}</CardDescription>
              </CardHeader>
              <CardContent>
                {trendScores && trendScores.length ? (
                  <div className="flex h-44 items-end gap-3">
                    {trendScores.map((value, index) => (
                      <div key={`${index}-${value}`} className="flex flex-1 flex-col items-center gap-2">
                        <div className="w-full rounded-t-lg bg-primary" style={{ height: `${Math.round(value * 1.55)}px` }} />
                        <span className="text-xs text-muted-foreground">{value}</span>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-sm text-muted-foreground">{t("dashboard.trend.empty")}</p>
                )}
              </CardContent>
            </Card>
          </TabsContent>
          <TabsContent value="review">
            <Card className="rounded-lg">
              <CardHeader>
                <CardTitle>{t("dashboard.review.title")}</CardTitle>
                <CardDescription>{t("dashboard.review.description")}</CardDescription>
              </CardHeader>
              <CardContent className="flex flex-col gap-3">
                {reviewQueue.length ? (
                  reviewQueue.map((item) => (
                    <div key={item} className="flex items-center justify-between rounded-lg border p-3">
                      <span>{item}</span>
                      <Badge variant="secondary">{t("dashboard.review.due")}</Badge>
                    </div>
                  ))
                ) : (
                  <p className="text-sm text-muted-foreground">{t("dashboard.review.empty")}</p>
                )}
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
        <Card className="rounded-lg bg-sidebar text-sidebar-foreground">
          <CardHeader>
            <CardTitle>{t("dashboard.insight.title")}</CardTitle>
            <CardDescription className="text-sidebar-foreground/70">{t("dashboard.insight.description")}</CardDescription>
          </CardHeader>
          <CardContent className="flex flex-col gap-4">
            {latestReport
              ? dimensionKeys.map((key) => {
                  const value = dimensionScores[key] ?? 0;
                  return (
                    <Progress key={key} value={Math.min(100, value)}>
                      <ProgressLabel>{t(`dashboard.insight.${key}`)}</ProgressLabel>
                      <span className="ml-auto text-sm text-sidebar-foreground/70 tabular-nums">{value}</span>
                    </Progress>
                  );
                })
              : <p className="text-sm text-sidebar-foreground/70">{t("dashboard.insight.empty")}</p>}
            <Button className="bg-sidebar-primary text-sidebar-primary-foreground hover:bg-sidebar-primary/85" nativeButton={false} render={<Link href="/practice/new" />}>
              <BookOpen data-icon="inline-start" />
              {t("dashboard.continuePlan")}
            </Button>
          </CardContent>
        </Card>
      </div>
      {pathProgress !== null ? (
        <p className="sr-only">{`Path progress ${pathProgress}%`}</p>
      ) : null}
    </AppShell>
  );
}
