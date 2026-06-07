"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  BookOpen,
  CheckCircle2,
  Flame,
  Mic,
  Play,
  RefreshCw,
  Sparkles,
  TrendingUp,
} from "lucide-react";

import { AppShell, PageHeader } from "@/components/app-shell";
import { MetricCard } from "@/components/metric-card";
import { Badge } from "@/components/ui/badge";
import { BorderBeam } from "@/components/ui/border-beam";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardAction,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { useAsyncResource } from "@/hooks/use-async-resource";
import { useI18n, type TranslationKey } from "@/i18n";
import {
  dailyTasks,
  history,
  learningPath,
  mistakes,
  recommendations,
  refreshRecommendations,
  vocabulary,
} from "@/lib/api";
import type { LearningPathStep, RecommendationItem, Recommendations } from "@/types/api";

const KIND_LABEL_KEYS: Record<string, TranslationKey> = {
  scenario: "dashboard.recommendations.kind.scenario",
  phrase_drill: "dashboard.recommendations.kind.phrase_drill",
  review_task: "dashboard.recommendations.kind.review_task",
};

function stepLabel(step: LearningPathStep, index: number): string {
  return (
    (typeof step.title === "string" && step.title) ||
    (typeof step.label === "string" && step.label) ||
    `Step ${index + 1}`
  );
}

function stepProgress(step: LearningPathStep): number {
  const raw = step.progress;
  if (typeof raw === "number" && Number.isFinite(raw)) {
    return Math.max(0, Math.min(100, raw));
  }
  return 0;
}

export default function DashboardPage() {
  const { t } = useI18n();

  const historyRes = useAsyncResource(history);
  const pathRes = useAsyncResource(learningPath);
  const tasksRes = useAsyncResource(dailyTasks);
  const mistakesRes = useAsyncResource(mistakes);
  const vocabularyRes = useAsyncResource(vocabulary);
  const [recs, setRecs] = useState<Recommendations | null>(null);
  const [refreshing, setRefreshing] = useState(false);

  const loadRecommendations = useCallback(() => {
    recommendations()
      .then(setRecs)
      .catch(() => undefined);
  }, []);

  useEffect(() => {
    loadRecommendations();
  }, [loadRecommendations]);

  const onRefresh = useCallback(() => {
    setRefreshing(true);
    refreshRecommendations()
      .then(setRecs)
      .catch(() => undefined)
      .finally(() => setRefreshing(false));
  }, []);

  const sessions = historyRes.data ?? [];
  const tasks = tasksRes.data ?? [];
  const pendingTasks = tasks.filter(
    (task) => task.status !== "done" && task.status !== "completed",
  );
  const learningPaths = pathRes.data?.learning_paths ?? [];
  const reviewTasks = pathRes.data?.review_tasks ?? [];
  const mistakeItems = mistakesRes.data ?? [];
  const vocabularyItems = vocabularyRes.data ?? [];
  const firstPath = learningPaths[0];
  const items = recs?.items ?? [];
  const recommendationReviewItems = items.filter((item) => item.kind !== "scenario");
  const sourceLabel = recs
    ? recs.source === "evidence"
      ? t("dashboard.recommendations.sourceEvidence")
      : t("dashboard.recommendations.sourceOnboarding")
    : null;

  const anyLoading =
    historyRes.loading ||
    pathRes.loading ||
    tasksRes.loading ||
    mistakesRes.loading ||
    vocabularyRes.loading;

  // If any source errored we cannot distinguish a brand-new user from an
  // outage, so the onboarding card must stay hidden and each errored section
  // keeps showing its own error state.
  const hasAnyError =
    historyRes.error !== null ||
    pathRes.error !== null ||
    tasksRes.error !== null ||
    mistakesRes.error !== null ||
    vocabularyRes.error !== null;

  // A brand-new user has no data across every source (and none of them errored).
  const isNewUser =
    !anyLoading &&
    !hasAnyError &&
    sessions.length === 0 &&
    learningPaths.length === 0 &&
    reviewTasks.length === 0 &&
    tasks.length === 0 &&
    mistakeItems.length === 0 &&
    vocabularyItems.length === 0;

  const reviewCount = reviewTasks.length + mistakeItems.length + vocabularyItems.length;
  const combinedReviewCount = reviewCount + recommendationReviewItems.length;

  function metricValue(loading: boolean, hasData: boolean, value: string): string {
    if (loading) {
      return t("dashboard.metrics.emptyDash");
    }
    if (!hasData) {
      return "0";
    }
    return value;
  }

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

      {isNewUser ? (
        <Card className="relative overflow-hidden rounded-lg">
          <BorderBeam size={180} duration={12} colorFrom="#22d3ee" colorTo="#0f766e" />
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Sparkles className="text-cyan-400" />
              {t("dashboard.empty.title")}
            </CardTitle>
            <CardDescription>{t("dashboard.empty.description")}</CardDescription>
          </CardHeader>
          <CardContent>
            <Button nativeButton={false} render={<Link href="/scenarios" />}>
              <Play data-icon="inline-start" />
              {t("dashboard.empty.action")}
            </Button>
          </CardContent>
        </Card>
      ) : null}

      <div className="grid gap-3 md:grid-cols-4">
        <MetricCard
          label={t("dashboard.metrics.sessions.label")}
          value={metricValue(historyRes.loading, sessions.length > 0, String(sessions.length))}
          detail={
            historyRes.error
              ? t("dashboard.sectionError")
              : sessions.length > 0
                ? t("dashboard.metrics.sessions.detail")
                : t("dashboard.metrics.sessions.empty")
          }
          icon={Mic}
          accent={sessions.length > 0 ? "primary" : "neutral"}
          animated={sessions.length > 0}
        />
        <MetricCard
          label={t("dashboard.metrics.score.label")}
          value={t("dashboard.metrics.emptyDash")}
          detail={t("dashboard.metrics.score.empty")}
          icon={TrendingUp}
          accent="neutral"
        />
        <MetricCard
          label={t("dashboard.metrics.tasks.label")}
          value={metricValue(tasksRes.loading, tasks.length > 0, String(pendingTasks.length))}
          detail={
            tasksRes.error
              ? t("dashboard.sectionError")
              : tasks.length > 0
                ? t("dashboard.metrics.tasks.detail")
                : t("dashboard.metrics.tasks.empty")
          }
          icon={CheckCircle2}
          accent={tasks.length > 0 ? "correction" : "neutral"}
          animated={tasks.length > 0}
        />
        <MetricCard
          label={t("dashboard.metrics.streak.label")}
          value={metricValue(historyRes.loading, sessions.length > 0, String(sessions.length))}
          detail={
            sessions.length > 0
              ? t("dashboard.metrics.streak.detail")
              : t("dashboard.metrics.streak.empty")
          }
          icon={Flame}
          accent={sessions.length > 0 ? "accent" : "neutral"}
          animated={sessions.length > 0}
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
                <CardTitle>{firstPath?.title ?? t("dashboard.path.title")}</CardTitle>
                <CardDescription>{t("dashboard.path.description")}</CardDescription>
                {firstPath ? (
                  <CardAction>
                    <Badge>{t("dashboard.review.due")}</Badge>
                  </CardAction>
                ) : null}
              </CardHeader>
              <CardContent>
                {pathRes.error ? (
                  <EmptyText labelKey="dashboard.sectionError" />
                ) : firstPath && firstPath.plan.length > 0 ? (
                  <div className="grid gap-3 md:grid-cols-3">
                    {firstPath.plan.map((step, index) => {
                      const label = stepLabel(step, index);
                      const value = stepProgress(step);
                      return (
                        <div
                          key={`${label}-${index}`}
                          className="rounded-lg border bg-muted/35 p-3"
                        >
                          <p className="text-sm font-medium">{label}</p>
                          <Progress value={value}>
                            <span className="ml-auto text-sm text-muted-foreground tabular-nums">
                              {value}%
                            </span>
                          </Progress>
                        </div>
                      );
                    })}
                  </div>
                ) : (
                  <EmptyText labelKey="dashboard.path.empty" />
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
                {/*
                  There is no side-effect-free aggregate reports endpoint yet, and
                  fetching per-session reports would trigger report generation. The
                  trend therefore shows an explicit empty state until such an
                  endpoint exists (see PR follow-up note).
                */}
                <EmptyText labelKey="dashboard.trend.empty" />
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="review">
            <Card className="rounded-lg">
              <CardHeader>
                <CardTitle>{t("dashboard.review.title")}</CardTitle>
                <CardDescription>{t("dashboard.review.description")}</CardDescription>
                {combinedReviewCount > 0 ? (
                  <CardAction>
                    <Badge variant="secondary">{combinedReviewCount}</Badge>
                  </CardAction>
                ) : null}
              </CardHeader>
              <CardContent className="flex flex-col gap-3">
                {combinedReviewCount === 0 ? (
                  <EmptyText labelKey="dashboard.review.empty" />
                ) : (
                  <>
                    {reviewTasks.map((task) => (
                      <ReviewRow
                        key={task.id}
                        title={task.title}
                        badge={t("dashboard.review.reviewTasksTitle")}
                      />
                    ))}
                    {mistakeItems.map((item) => (
                      <ReviewRow
                        key={item.id}
                        title={item.corrected || item.original}
                        badge={t("dashboard.review.mistakesTitle")}
                      />
                    ))}
                    {vocabularyItems.map((item) => (
                      <ReviewRow
                        key={item.id}
                        title={item.phrase}
                        badge={t("dashboard.review.phrasesTitle")}
                      />
                    ))}
                    {recommendationReviewItems.map((item) => (
                      <ReviewRow
                        key={`recommendation-${item.key}`}
                        title={item.title}
                        badge={resolveKindLabel(item, t)}
                      />
                    ))}
                  </>
                )}
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>

        <Card className="rounded-lg bg-sidebar text-sidebar-foreground">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Sparkles className="size-4" />
              {t("dashboard.recommendations.title")}
            </CardTitle>
            <CardDescription className="text-sidebar-foreground/70">
              {t("dashboard.recommendations.description")}
            </CardDescription>
            <CardAction>
              <Button
                variant="ghost"
                size="sm"
                className="text-sidebar-foreground hover:bg-sidebar-accent/30"
                onClick={onRefresh}
                disabled={refreshing}
              >
                <RefreshCw data-icon="inline-start" />
                {t("dashboard.recommendations.refresh")}
              </Button>
            </CardAction>
          </CardHeader>
          <CardContent className="flex flex-col gap-3">
            {sourceLabel ? (
              <Badge variant="secondary" className="w-fit">
                {sourceLabel}
              </Badge>
            ) : null}
            {items.length === 0 ? (
              <p className="text-sm text-sidebar-foreground/70">
                {t("dashboard.recommendations.empty")}
              </p>
            ) : (
              items.map((item) => (
                <RecommendationRow
                  key={item.key}
                  item={item}
                  kindLabel={resolveKindLabel(item, t)}
                />
              ))
            )}
            <Button
              className="bg-sidebar-primary text-sidebar-primary-foreground hover:bg-sidebar-primary/85"
              nativeButton={false}
              render={<Link href="/scenarios" />}
            >
              <BookOpen data-icon="inline-start" />
              {t("dashboard.continuePlan")}
            </Button>
          </CardContent>
        </Card>
      </div>
    </AppShell>
  );
}

function resolveKindLabel(item: RecommendationItem, t: (key: TranslationKey) => string): string {
  const key = KIND_LABEL_KEYS[item.kind];
  return key ? t(key) : item.kind;
}

function RecommendationRow({ item, kindLabel }: { item: RecommendationItem; kindLabel: string }) {
  return (
    <div className="rounded-lg border border-sidebar-border/40 bg-sidebar-accent/20 p-3">
      <div className="flex items-center justify-between gap-2">
        <span className="text-sm font-medium">{item.title}</span>
        <Badge variant="secondary" className="shrink-0">
          {kindLabel}
        </Badge>
      </div>
      <p className="mt-1 text-xs text-sidebar-foreground/70">{item.reason}</p>
    </div>
  );
}

function EmptyText({ labelKey }: { labelKey: TranslationKey }) {
  const { t } = useI18n();
  return <p className="text-sm text-muted-foreground">{t(labelKey)}</p>;
}

function ReviewRow({ title, badge }: { title: string; badge: string }) {
  return (
    <div className="flex items-center justify-between gap-3 rounded-lg border p-3">
      <span className="min-w-0 truncate">{title}</span>
      <Badge variant="secondary" className="shrink-0">
        {badge}
      </Badge>
    </div>
  );
}
