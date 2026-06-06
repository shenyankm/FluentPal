"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowRight, BriefcaseBusiness, Target } from "lucide-react";

import { Alert, AlertDescription } from "@/components/ui/alert";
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
import { useI18n } from "@/i18n";
import { createSession, defaultSessionConfig, scenarios } from "@/lib/api";
import type { Scenario } from "@/types/api";

type ScenarioError = { message: string } | { key: "scenarios.errorFallback" };

function scenarioError(err: unknown): ScenarioError {
  return err instanceof Error ? { message: err.message } : { key: "scenarios.errorFallback" };
}

export function ScenarioList() {
  const router = useRouter();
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
  const [error, setError] = useState<ScenarioError | null>(null);
  const displayItems = items ?? fallbackScenarios;
  const errorMessage = error ? ("message" in error ? error.message : t(error.key)) : null;

  useEffect(() => {
    scenarios()
      .then(setItems)
      .catch((err) => setError(scenarioError(err)));
  }, []);

  async function start(scenario: Scenario) {
    if (scenario.id === "demo") {
      router.push("/practice/demo-session");
      return;
    }
    const data = await createSession(scenario.id, defaultSessionConfig(scenario));
    router.push(`/practice/${data.session.id}`);
  }

  return (
    <div className="flex flex-col gap-4">
      {errorMessage ? (
        <Alert>
          <Target />
          <AlertDescription>{errorMessage}</AlertDescription>
        </Alert>
      ) : null}
      <div className="grid gap-4 md:grid-cols-3">
        {displayItems.map((scenario, index) => (
          <Card key={scenario.id} className="relative min-h-64 rounded-lg">
            {index === 0 ? (
              <BorderBeam size={120} duration={10} colorFrom="#22d3ee" colorTo="#0f766e" />
            ) : null}
            <CardHeader>
              <div className="grid size-10 place-items-center rounded-lg bg-primary/10 text-primary">
                <BriefcaseBusiness />
              </div>
              <CardAction>
                <Badge variant={index === 0 ? "default" : "secondary"}>{scenario.level}</Badge>
              </CardAction>
              <CardTitle className="text-xl">
                {scenario.id === "demo" ? (
                  scenario.title
                ) : (
                  <Link href={`/scenarios/${scenario.id}`} className="hover:underline">
                    {scenario.title}
                  </Link>
                )}
              </CardTitle>
              <CardDescription>{scenario.description}</CardDescription>
            </CardHeader>
            <CardContent className="flex flex-1 flex-col gap-4">
              <ul className="flex flex-col gap-2 text-sm text-muted-foreground">
                {scenario.goals.slice(0, 3).map((goal) => (
                  <li key={goal} className="flex gap-2">
                    <span className="mt-2 size-1.5 shrink-0 rounded-full bg-primary" />
                    <span>{goal}</span>
                  </li>
                ))}
              </ul>
              <Button className="mt-auto" onClick={() => void start(scenario)}>
                {t("scenarios.startPractice")}
                <ArrowRight data-icon="inline-end" />
              </Button>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
