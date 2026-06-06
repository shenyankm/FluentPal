"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  ArrowLeft,
  ArrowRight,
  ClipboardCheck,
  MessageSquare,
  Sparkles,
  Target,
  Users,
} from "lucide-react";

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { buttonVariants } from "@/components/ui/button";
import {
  Card,
  CardAction,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useI18n } from "@/i18n";
import { cn } from "@/lib/utils";
import { scenario as fetchScenario, scenarioPhrases, scenarioRubric } from "@/lib/api";
import type { Scenario, ScenarioPhrase, ScenarioRubric } from "@/types/api";

type DetailState =
  | { status: "loading" }
  | { status: "not-found" }
  | { status: "error" }
  | {
      status: "ready";
      scenario: Scenario;
      phrases: ScenarioPhrase[];
      rubric: ScenarioRubric | null;
    };

function isNotFound(error: unknown): boolean {
  const text = error instanceof Error ? error.message : String(error);
  return text.includes("scenario_not_found") || text.includes("404");
}

export function ScenarioDetail({ scenarioId }: { scenarioId: string }) {
  const { t } = useI18n();
  const [state, setState] = useState<DetailState>({ status: "loading" });

  useEffect(() => {
    let active = true;
    setState({ status: "loading" });

    async function load() {
      try {
        const detail = await fetchScenario(scenarioId);
        // Phrases and rubric are supporting data; a failure there should not hide the scenario.
        const [phrases, rubric] = await Promise.all([
          scenarioPhrases(scenarioId).catch(() => [] as ScenarioPhrase[]),
          scenarioRubric(scenarioId).catch(() => null),
        ]);
        if (active) {
          setState({ status: "ready", scenario: detail, phrases, rubric });
        }
      } catch (error) {
        if (active) {
          setState({ status: isNotFound(error) ? "not-found" : "error" });
        }
      }
    }

    void load();
    return () => {
      active = false;
    };
  }, [scenarioId]);

  if (state.status === "loading") {
    return (
      <div className="flex flex-col gap-4" data-testid="scenario-detail-loading">
        <Skeleton className="h-40 w-full rounded-lg" />
        <div className="grid gap-4 md:grid-cols-2">
          <Skeleton className="h-48 w-full rounded-lg" />
          <Skeleton className="h-48 w-full rounded-lg" />
        </div>
      </div>
    );
  }

  if (state.status === "not-found") {
    return (
      <Alert>
        <Target />
        <AlertTitle>{t("scenarios.detail.notFound.title")}</AlertTitle>
        <AlertDescription className="flex flex-col items-start gap-3">
          <span>{t("scenarios.detail.notFound.description")}</span>
          <Link className={cn(buttonVariants({ variant: "outline" }))} href="/scenarios">
            <ArrowLeft data-icon="inline-start" />
            {t("scenarios.detail.back")}
          </Link>
        </AlertDescription>
      </Alert>
    );
  }

  if (state.status === "error") {
    return (
      <Alert>
        <Target />
        <AlertTitle>{t("scenarios.detail.loadError")}</AlertTitle>
        <AlertDescription className="flex flex-col items-start gap-3">
          <Link className={cn(buttonVariants({ variant: "outline" }))} href="/scenarios">
            <ArrowLeft data-icon="inline-start" />
            {t("scenarios.detail.back")}
          </Link>
        </AlertDescription>
      </Alert>
    );
  }

  const { scenario, phrases, rubric } = state;

  return (
    <div className="flex flex-col gap-4">
      <Card className="relative rounded-lg">
        <CardHeader>
          <div className="grid size-10 place-items-center rounded-lg bg-primary/10 text-primary">
            <Sparkles />
          </div>
          <CardAction>
            <Badge>{scenario.level}</Badge>
          </CardAction>
          <CardTitle className="text-2xl">{scenario.title}</CardTitle>
          <CardDescription>{scenario.description}</CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col gap-4">
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="flex items-center gap-2 rounded-lg border bg-muted/35 p-3 text-sm">
              <Users className="text-muted-foreground" />
              <span className="text-muted-foreground">{t("scenarios.detail.aiRole")}:</span>
              <span className="font-medium">{scenario.ai_role}</span>
            </div>
            <div className="flex items-center gap-2 rounded-lg border bg-muted/35 p-3 text-sm">
              <Users className="text-muted-foreground" />
              <span className="text-muted-foreground">{t("scenarios.detail.userRole")}:</span>
              <span className="font-medium">{scenario.user_role}</span>
            </div>
          </div>
          <Link
            className={cn(buttonVariants())}
            href={`/practice/new?scenario=${encodeURIComponent(scenario.id)}`}
          >
            {t("scenarios.startPractice")}
            <ArrowRight data-icon="inline-end" />
          </Link>
        </CardContent>
      </Card>

      <div className="grid gap-4 md:grid-cols-2">
        <Card className="rounded-lg">
          <CardHeader>
            <div className="flex items-center gap-2">
              <Target className="text-primary" />
              <CardTitle className="text-lg">{t("scenarios.detail.goals.title")}</CardTitle>
            </div>
          </CardHeader>
          <CardContent>
            <ul className="flex flex-col gap-2 text-sm text-muted-foreground">
              {scenario.goals.map((goal) => (
                <li key={goal} className="flex gap-2">
                  <span className="mt-2 size-1.5 shrink-0 rounded-full bg-primary" />
                  <span>{goal}</span>
                </li>
              ))}
            </ul>
          </CardContent>
        </Card>

        <Card className="rounded-lg">
          <CardHeader>
            <div className="flex items-center gap-2">
              <MessageSquare className="text-primary" />
              <CardTitle className="text-lg">{t("scenarios.detail.opening.title")}</CardTitle>
            </div>
          </CardHeader>
          <CardContent>
            <p className="text-sm leading-6 text-muted-foreground">{scenario.opening_message}</p>
          </CardContent>
        </Card>
      </div>

      <Card className="rounded-lg">
        <CardHeader>
          <div className="flex items-center gap-2">
            <Sparkles className="text-primary" />
            <CardTitle className="text-lg">{t("scenarios.detail.phrases.title")}</CardTitle>
          </div>
        </CardHeader>
        <CardContent>
          {phrases.length === 0 ? (
            <p className="text-sm text-muted-foreground">{t("scenarios.detail.phrases.empty")}</p>
          ) : (
            <ul className="flex flex-col gap-3">
              {phrases.map((phrase) => (
                <li key={phrase.id} className="rounded-lg border bg-muted/35 p-3">
                  <p className="text-sm font-medium">{phrase.text}</p>
                  {phrase.translation ? (
                    <p className="mt-1 text-sm text-muted-foreground">{phrase.translation}</p>
                  ) : null}
                  {phrase.usage_note ? (
                    <p className="mt-1 text-xs text-muted-foreground">{phrase.usage_note}</p>
                  ) : null}
                  {phrase.tags.length > 0 ? (
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {phrase.tags.map((tag) => (
                        <Badge key={tag} variant="secondary">
                          {tag}
                        </Badge>
                      ))}
                    </div>
                  ) : null}
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>

      <Card className="rounded-lg">
        <CardHeader>
          <div className="flex items-center gap-2">
            <ClipboardCheck className="text-primary" />
            <CardTitle className="text-lg">{t("scenarios.detail.rubric.title")}</CardTitle>
          </div>
        </CardHeader>
        <CardContent>
          {rubric ? (
            <div className="flex flex-col gap-1">
              <p className="text-sm font-medium">{rubric.title}</p>
              {rubric.description ? (
                <p className="text-sm text-muted-foreground">{rubric.description}</p>
              ) : null}
            </div>
          ) : (
            <p className="text-sm text-muted-foreground">{t("scenarios.detail.rubric.empty")}</p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
