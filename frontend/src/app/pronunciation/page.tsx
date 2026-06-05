"use client";

import { useState } from "react";
import { Gauge, Mic, PauseCircle, Send, Timer } from "lucide-react";

import { AppShell, PageHeader } from "@/components/app-shell";
import { MetricCard } from "@/components/metric-card";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Field, FieldDescription, FieldGroup, FieldLabel } from "@/components/ui/field";
import { Textarea } from "@/components/ui/textarea";
import { apiFetch } from "@/lib/api";

export default function PronunciationPage() {
  const [text, setText] = useState("I am working on improving my spoken English.");
  const [score, setScore] = useState<Record<string, number | string> | null>(null);

  async function assess() {
    setScore(await apiFetch("/api/v1/pronunciation/assess", { method: "POST", body: JSON.stringify({ text, reference_text: text, duration_sec: 5, pause_sec: 0.5 }) }));
  }

  return (
    <AppShell>
      <PageHeader title="Pronunciation training" description="Follow-up reading mode with speech rate, pause ratio, filler count, completeness, intelligibility, and score." />
      <Card className="rounded-lg">
        <CardHeader>
          <CardTitle>Reading drill</CardTitle>
          <CardDescription>Use this sentence for a short pronunciation assessment.</CardDescription>
        </CardHeader>
        <CardContent>
          <FieldGroup>
            <Field>
              <FieldLabel htmlFor="read-aloud">Read aloud sentence</FieldLabel>
              <FieldDescription>The current backend accepts text and metadata, so the UI keeps the same payload shape.</FieldDescription>
              <Textarea id="read-aloud" className="min-h-28" value={text} onChange={(event) => setText(event.target.value)} />
            </Field>
            <Button onClick={() => void assess()}>
              <Send data-icon="inline-start" />
              Assess pronunciation
            </Button>
          </FieldGroup>
        </CardContent>
      </Card>
      {score ? (
        <div className="grid gap-3 md:grid-cols-4">
          <MetricCard label="Score" value={String(score.score)} detail="Overall pronunciation" icon={Gauge} progress={Number(score.score)} animated />
          <MetricCard label="Pace" value={String(score.speech_rate_wpm)} detail="Words per minute" icon={Timer} accent="accent" animated />
          <MetricCard label="Pause" value={String(score.pause_ratio)} detail="Pause ratio" icon={PauseCircle} accent="neutral" animated />
          <MetricCard label="Fillers" value={String(score.filler_count)} detail="Detected filler words" icon={Mic} accent="correction" animated />
        </div>
      ) : null}
    </AppShell>
  );
}
