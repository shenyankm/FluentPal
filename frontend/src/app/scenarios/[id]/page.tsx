"use client";

import { use } from "react";

import { ScenarioDetail } from "@/components/ScenarioDetail";
import { AppShell, PageHeader } from "@/components/app-shell";

export default function ScenarioDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);

  return (
    <AppShell>
      <PageHeader titleKey="scenarios.detail.title" descriptionKey="scenarios.detail.description" />
      <ScenarioDetail scenarioId={id} />
    </AppShell>
  );
}
