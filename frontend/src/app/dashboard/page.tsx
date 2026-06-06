"use client";

import Link from "next/link";
import { BookOpen, CheckCircle2, Flame, Mic, Play, TrendingUp } from "lucide-react";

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
import { Progress, ProgressLabel } from "@/components/ui/progress";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { useI18n } from "@/i18n";

export default function DashboardPage() {
  const { t } = useI18n();
  const pathItems = [
    { label: t("dashboard.path.selfIntroduction"), value: 90 },
    { label: t("dashboard.path.projectExample"), value: 62 },
    { label: t("dashboard.path.followUp"), value: 35 },
  ];
  const reviewItems = [
    t("dashboard.review.phraseWant"),
    t("dashboard.review.phraseConcrete"),
    t("dashboard.review.phraseProjects"),
  ];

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
                {reviewItems.map((item) => (
                  <div
                    key={item}
                    className="flex items-center justify-between rounded-lg border p-3"
                  >
                    <span>{item}</span>
                    <Badge variant="secondary">{t("dashboard.review.due")}</Badge>
                  </div>
                ))}
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
        <Card className="rounded-lg bg-sidebar text-sidebar-foreground">
          <CardHeader>
            <CardTitle>{t("dashboard.insight.title")}</CardTitle>
            <CardDescription className="text-sidebar-foreground/70">
              {t("dashboard.insight.description")}
            </CardDescription>
          </CardHeader>
          <CardContent className="flex flex-col gap-4">
            {[
              [t("dashboard.insight.fluency"), 74],
              [t("dashboard.insight.grammar"), 79],
              [t("dashboard.insight.vocabulary"), 80],
            ].map(([label, value]) => (
              <Progress key={label} value={Number(value)}>
                <ProgressLabel>{label}</ProgressLabel>
                <span className="ml-auto text-sm text-sidebar-foreground/70 tabular-nums">
                  {value}%
                </span>
              </Progress>
            ))}
            <Button
              className="bg-sidebar-primary text-sidebar-primary-foreground hover:bg-sidebar-primary/85"
              nativeButton={false}
              render={<Link href="/practice/new" />}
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
