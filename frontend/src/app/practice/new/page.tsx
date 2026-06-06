"use client";

import { ScenarioList } from "@/components/ScenarioList";
import { AppShell, PageHeader } from "@/components/app-shell";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { useI18n } from "@/i18n";

export default function NewPracticePage() {
  const { t } = useI18n();
  const setupItems = [
    t("practiceSetup.role"),
    t("practiceSetup.duration"),
    t("practiceSetup.correction"),
    t("practiceSetup.voice"),
  ];

  return (
    <AppShell>
      <PageHeader
        titleKey="practiceSetup.title"
        descriptionKey="practiceSetup.description"
        showLiveBadge
      />
      <Card className="rounded-lg">
        <CardContent className="grid gap-3 md:grid-cols-4">
          {setupItems.map((item) => (
            <div
              key={item}
              className="flex items-center justify-between rounded-lg border bg-muted/35 p-3 text-sm"
            >
              <span>{item}</span>
              <Badge variant="secondary">{t("common.default")}</Badge>
            </div>
          ))}
        </CardContent>
      </Card>
      <ScenarioList />
    </AppShell>
  );
}
