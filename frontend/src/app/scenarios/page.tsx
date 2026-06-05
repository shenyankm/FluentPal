import { ScenarioList } from "@/components/ScenarioList";
import { AppShell, PageHeader } from "@/components/app-shell";

export default function ScenariosPage() {
  return (
    <AppShell>
      <PageHeader title="Scenario library" description="Choose interviews, ordering, meetings, business calls, travel, or everyday conversation practice." />
      <ScenarioList />
    </AppShell>
  );
}
