import { ScenarioList } from "@/components/ScenarioList";
import { AppShell, PageHeader } from "@/components/app-shell";

export default function ScenariosPage() {
  return (
    <AppShell>
      <PageHeader
        titleKey="scenarios.library.title"
        descriptionKey="scenarios.library.description"
      />
      <ScenarioList />
    </AppShell>
  );
}
