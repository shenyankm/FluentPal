"use client";

import { useEffect, useState } from "react";
import { Plus } from "lucide-react";

import { AppShell, PageHeader } from "@/components/app-shell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Field, FieldGroup, FieldLabel } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { Progress } from "@/components/ui/progress";
import { apiFetch } from "@/lib/api";

type Vocab = { id: string; phrase: string; translation: string; example_sentence: string; mastery: number };

export default function VocabularyPage() {
  const [items, setItems] = useState<Vocab[]>([]);
  const [phrase, setPhrase] = useState("Let me give you a concrete example.");

  useEffect(() => {
    apiFetch<Vocab[]>("/api/v1/vocabulary").then(setItems).catch(() => undefined);
  }, []);

  async function add() {
    await apiFetch("/api/v1/vocabulary", { method: "POST", body: JSON.stringify({ phrase }) });
    setItems(await apiFetch<Vocab[]>("/api/v1/vocabulary"));
  }

  return (
    <AppShell>
      <PageHeader title="Phrase review" description="Collect recommended phrases and review them with spaced repetition." />
      <Card className="rounded-lg">
        <CardContent>
          <FieldGroup className="md:grid md:grid-cols-[1fr_auto] md:items-end">
            <Field>
              <FieldLabel htmlFor="phrase">Phrase</FieldLabel>
              <Input id="phrase" value={phrase} onChange={(event) => setPhrase(event.target.value)} />
            </Field>
            <Button onClick={() => void add()}>
              <Plus data-icon="inline-start" />
              Add phrase
            </Button>
          </FieldGroup>
        </CardContent>
      </Card>
      <div className="grid gap-4 md:grid-cols-3">
        {items.map((item) => (
          <Card key={item.id} className="rounded-lg">
            <CardHeader>
              <CardTitle>{item.phrase}</CardTitle>
              <CardDescription>{item.translation || item.example_sentence}</CardDescription>
            </CardHeader>
            <CardContent className="flex flex-col gap-3">
              <div className="flex items-center justify-between gap-3">
                <Badge variant="secondary">Mastery {item.mastery}/5</Badge>
              </div>
              <Progress value={Math.min(100, item.mastery * 20)} />
            </CardContent>
          </Card>
        ))}
        {!items.length ? (
          <Card className="rounded-lg">
            <CardContent className="text-muted-foreground">No phrases saved yet.</CardContent>
          </Card>
        ) : null}
      </div>
    </AppShell>
  );
}
