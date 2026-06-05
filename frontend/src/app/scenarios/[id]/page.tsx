import { ScenarioList } from "@/components/ScenarioList";
import { AppShell, PageHeader } from "@/components/app-shell";

export default function ScenarioDetailPage() {
  return (
    <AppShell>
      <PageHeader title="Scenario detail" description="Review goals, target phrases, scoring rubric, and start a configured practice session." />
      <ScenarioList />
    </AppShell>
  );
}
