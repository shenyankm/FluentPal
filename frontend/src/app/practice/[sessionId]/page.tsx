import { PracticeRoom } from "@/components/PracticeRoom";
import { AppShell, PageHeader } from "@/components/app-shell";

export default function PracticeSessionPage() {
  return (
    <AppShell>
      <PageHeader
        titleKey="practiceSession.title"
        descriptionKey="practiceSession.description"
        showLiveBadge
      />
      <PracticeRoom />
    </AppShell>
  );
}
