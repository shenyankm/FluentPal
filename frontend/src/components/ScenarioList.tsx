"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { ArrowRight, BriefcaseBusiness, Target } from "lucide-react";

import { Alert, AlertDescription } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { BorderBeam } from "@/components/ui/border-beam";
import { Button } from "@/components/ui/button";
import { Card, CardAction, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { createSession, scenarios } from "@/lib/api";
import type { Scenario } from "@/types/api";

const fallbackScenarios: Scenario[] = [
  {
    id: "demo",
    category_id: null,
    slug: "behavioral-interview",
    title: "Behavioral Interview",
    description: "Practice STAR answers with an HR interviewer.",
    level: "B1",
    ai_role: "HR interviewer",
    user_role: "candidate",
    goals: ["answer behavioral questions", "use STAR structure", "reduce grammar errors"],
    opening_message: "Tell me about a time you solved a difficult problem.",
    is_active: true,
  },
];

export function ScenarioList() {
  const router = useRouter();
  const [items, setItems] = useState<Scenario[]>(fallbackScenarios);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    scenarios().then(setItems).catch((err) => setError(err instanceof Error ? err.message : "Using built-in demo scenarios"));
  }, []);

  async function start(scenario: Scenario) {
    if (scenario.id === "demo") {
      router.push("/practice/demo-session");
      return;
    }
    const data = await createSession(scenario);
    router.push(`/practice/${data.session.id}`);
  }

  return (
    <div className="flex flex-col gap-4">
      {error ? (
        <Alert>
          <Target />
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      ) : null}
      <div className="grid gap-4 md:grid-cols-3">
        {items.map((scenario, index) => (
          <Card key={scenario.id} className="relative min-h-64 rounded-lg">
            {index === 0 ? <BorderBeam size={120} duration={10} colorFrom="#22d3ee" colorTo="#0f766e" /> : null}
            <CardHeader>
              <div className="grid size-10 place-items-center rounded-lg bg-primary/10 text-primary">
                <BriefcaseBusiness />
              </div>
              <CardAction>
                <Badge variant={index === 0 ? "default" : "secondary"}>{scenario.level}</Badge>
              </CardAction>
              <CardTitle className="text-xl">{scenario.title}</CardTitle>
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
                Start practice
                <ArrowRight data-icon="inline-end" />
              </Button>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
