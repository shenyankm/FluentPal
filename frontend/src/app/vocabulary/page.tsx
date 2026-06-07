"use client";

import { useEffect, useState } from "react";
import { Plus } from "lucide-react";

import { AppShell, PageHeader } from "@/components/app-shell";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Field, FieldGroup, FieldLabel } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { Progress } from "@/components/ui/progress";
import { useI18n } from "@/i18n";
import { apiFetch } from "@/lib/api";

type Vocab = {
  id: string;
  phrase: string;
  translation: string;
  example_sentence: string;
  mastery: number;
};

export default function VocabularyPage() {
  const { t } = useI18n();
  const [items, setItems] = useState<Vocab[]>([]);
  const [phrase, setPhrase] = useState("Let me give you a concrete example.");
  const [loadError, setLoadError] = useState(false);
  const [saveError, setSaveError] = useState(false);

  useEffect(() => {
    apiFetch<Vocab[]>("/api/v1/vocabulary")
      .then((vocabulary) => {
        setItems(vocabulary);
        setLoadError(false);
      })
      .catch(() => setLoadError(true));
  }, []);

  async function add() {
    try {
      setSaveError(false);
      await apiFetch("/api/v1/vocabulary", { method: "POST", body: JSON.stringify({ phrase }) });
      setItems(await apiFetch<Vocab[]>("/api/v1/vocabulary"));
      setLoadError(false);
    } catch {
      setSaveError(true);
    }
  }

  return (
    <AppShell>
      <PageHeader titleKey="vocabulary.title" descriptionKey="vocabulary.description" />
      <Card className="rounded-lg">
        <CardContent>
          <FieldGroup className="md:grid md:grid-cols-[1fr_auto] md:items-end">
            <Field>
              <FieldLabel htmlFor="phrase">{t("vocabulary.phrase")}</FieldLabel>
              <Input
                id="phrase"
                value={phrase}
                onChange={(event) => setPhrase(event.target.value)}
              />
            </Field>
            <Button onClick={() => void add()}>
              <Plus data-icon="inline-start" />
              {t("vocabulary.addPhrase")}
            </Button>
          </FieldGroup>
        </CardContent>
      </Card>
      {loadError ? (
        <Alert variant="destructive">
          <AlertDescription>{t("vocabulary.loadError")}</AlertDescription>
        </Alert>
      ) : null}
      {saveError ? (
        <Alert variant="destructive">
          <AlertDescription>{t("vocabulary.saveError")}</AlertDescription>
        </Alert>
      ) : null}
      <div className="grid gap-4 md:grid-cols-3">
        {items.map((item) => (
          <Card key={item.id} className="rounded-lg">
            <CardHeader>
              <CardTitle>{item.phrase}</CardTitle>
              <CardDescription>{item.translation || item.example_sentence}</CardDescription>
            </CardHeader>
            <CardContent className="flex flex-col gap-3">
              <div className="flex items-center justify-between gap-3">
                <Badge variant="secondary">
                  {t("vocabulary.mastery", { mastery: item.mastery })}
                </Badge>
              </div>
              <Progress value={Math.min(100, item.mastery * 20)} />
            </CardContent>
          </Card>
        ))}
        {!loadError && !items.length ? (
          <Card className="rounded-lg">
            <CardContent className="text-muted-foreground">{t("vocabulary.empty")}</CardContent>
          </Card>
        ) : null}
      </div>
    </AppShell>
  );
}
