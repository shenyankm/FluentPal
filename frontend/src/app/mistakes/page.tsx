"use client";

import { useEffect, useState } from "react";

import { AppShell, PageHeader } from "@/components/app-shell";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { useI18n } from "@/i18n";
import { apiFetch } from "@/lib/api";

export default function MistakesPage() {
  const { t } = useI18n();
  const [items, setItems] = useState<Record<string, string>[]>([]);

  useEffect(() => {
    apiFetch<Record<string, string>[]>("/api/v1/mistakes")
      .then(setItems)
      .catch(() => undefined);
  }, []);

  return (
    <AppShell>
      <PageHeader titleKey="mistakes.title" descriptionKey="mistakes.description" />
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
        {!items.length ? (
          <Card className="rounded-lg">
            <CardContent>{t("mistakes.empty")}</CardContent>
          </Card>
        ) : null}
      </div>
    </AppShell>
  );
}
