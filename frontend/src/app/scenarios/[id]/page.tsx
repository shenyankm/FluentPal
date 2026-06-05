import { ScenarioList } from "@/components/ScenarioList";
import { AppShell, PageHeader } from "@/components/app-shell";

export default function ScenarioDetailPage() {
  return (
    <AppShell>
      <PageHeader titleKey="scenarios.detail.title" descriptionKey="scenarios.detail.description" />
      <ScenarioList />
    </AppShell>
  );
}
