import { PracticeSetup } from "@/components/PracticeSetup";
import { AppShell, PageHeader } from "@/components/app-shell";

export default function NewPracticePage() {
  return (
    <AppShell>
      <PageHeader titleKey="practiceSetup.title" descriptionKey="practiceSetup.description" showLiveBadge />
      <PracticeSetup />
    </AppShell>
  );
}
