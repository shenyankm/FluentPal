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
import { useI18n } from "@/i18n";
import type { TranslationKey } from "@/i18n";
import { recommendations, refreshRecommendations } from "@/lib/api";
import type { RecommendationItem, Recommendations } from "@/types/api";

const KIND_LABEL_KEYS: Record<string, TranslationKey> = {
  scenario: "dashboard.recommendations.kind.scenario",
  phrase_drill: "dashboard.recommendations.kind.phrase_drill",
  review_task: "dashboard.recommendations.kind.review_task",
};

export default function DashboardPage() {
  const { t } = useI18n();
  const [recs, setRecs] = useState<Recommendations | null>(null);
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(() => {
    recommendations()
      .then(setRecs)
      .catch(() => undefined);
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const onRefresh = useCallback(() => {
    setRefreshing(true);
    refreshRecommendations()
      .then(setRecs)
      .catch(() => undefined)
      .finally(() => setRefreshing(false));
  }, []);

  const pathItems = [
    { label: t("dashboard.path.selfIntroduction"), value: 90 },
    { label: t("dashboard.path.projectExample"), value: 62 },
    { label: t("dashboard.path.followUp"), value: 35 },
  ];

  const items = recs?.items ?? [];
  const sourceLabel = recs
    ? recs.source === "evidence"
      ? t("dashboard.recommendations.sourceEvidence")
      : t("dashboard.recommendations.sourceOnboarding")
    : null;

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
      <div className="grid gap-3 md:grid-cols-4">
        <MetricCard
          label={t("dashboard.metrics.today.label")}
          value="20m"
          detail={t("dashboard.metrics.today.detail")}
          icon={Mic}
          trend="+18%"
          progress={72}
          animated
        />
        <MetricCard
          label={t("dashboard.metrics.score.label")}
          value="78"
          detail={t("dashboard.metrics.score.detail")}
          icon={TrendingUp}
          trend="+6%"
          progress={78}
          animated
        />
        <MetricCard
          label={t("dashboard.metrics.tasks.label")}
          value="3"
          detail={t("dashboard.metrics.tasks.detail")}
          icon={CheckCircle2}
          accent="correction"
          animated
        />
        <MetricCard
          label={t("dashboard.metrics.streak.label")}
          value="12"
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
                <CardTitle>{t("dashboard.path.title")}</CardTitle>
                <CardDescription>{t("dashboard.path.description")}</CardDescription>
                <CardAction>
                  <Badge>B1</Badge>
                </CardAction>
              </CardHeader>
              <CardContent className="grid gap-3 md:grid-cols-3">
                {pathItems.map((item) => (
                  <div key={item.label} className="rounded-lg border bg-muted/35 p-3">
                    <p className="text-sm font-medium">{item.label}</p>
                    <Progress value={item.value}>
                      <span className="ml-auto text-sm text-muted-foreground tabular-nums">
                        {item.value}%
                      </span>
                    </Progress>
                  </div>
                ))}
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
                <div className="flex h-44 items-end gap-3">
                  {[62, 68, 72, 78, 74, 81, 84].map((value) => (
                    <div key={value} className="flex flex-1 flex-col items-center gap-2">
                      <div
                        className="w-full rounded-t-lg bg-primary"
                        style={{ height: `${Math.round(value * 1.55)}px` }}
                      />
                      <span className="text-xs text-muted-foreground">{value}</span>
                    </div>
                  ))}
                </div>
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
                {items
                  .filter((item) => item.kind !== "scenario")
                  .map((item) => (
                    <div
                      key={item.key}
                      className="flex items-center justify-between gap-3 rounded-lg border p-3"
                    >
                      <span>{item.title}</span>
                      <Badge variant="secondary">{t("dashboard.review.due")}</Badge>
                    </div>
                  ))}
                {items.filter((item) => item.kind !== "scenario").length === 0 ? (
                  <p className="text-sm text-muted-foreground">
                    {t("dashboard.recommendations.empty")}
                  </p>
                ) : null}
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
