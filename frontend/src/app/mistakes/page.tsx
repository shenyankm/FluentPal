"use client";

import { useEffect, useState } from "react";

import { AppShell, PageHeader } from "@/components/app-shell";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { useI18n } from "@/i18n";
import { apiFetch } from "@/lib/api";

export default function MistakesPage() {
  const { t } = useI18n();
  const [items, setItems] = useState<Record<string, string>[]>([]);
  const [loadError, setLoadError] = useState(false);

  useEffect(() => {
    apiFetch<Record<string, string>[]>("/api/v1/mistakes")
      .then((mistakes) => {
        setItems(mistakes);
        setLoadError(false);
      })
      .catch(() => setLoadError(true));
  }, []);

  return (
    <AppShell>
      <PageHeader titleKey="mistakes.title" descriptionKey="mistakes.description" />
      {loadError ? (
        <Alert variant="destructive">
          <AlertDescription>{t("mistakes.loadError")}</AlertDescription>
        </Alert>
      ) : null}
      <div className="grid gap-4 md:grid-cols-2">
        {items.map((item) => (
          <Card key={item.id} className="rounded-lg">
            <CardHeader>
              <Badge variant="destructive">{item.category}</Badge>
              <CardTitle>{item.original}</CardTitle>
              <CardDescription>{item.note}</CardDescription>
            </CardHeader>
            <CardContent>
              <p className="font-medium text-primary">{item.corrected}</p>
            </CardContent>
          </Card>
        ))}
        {!loadError && !items.length ? (
          <Card className="rounded-lg">
            <CardContent>{t("mistakes.empty")}</CardContent>
          </Card>
        ) : null}
      </div>
    </AppShell>
  );
}
