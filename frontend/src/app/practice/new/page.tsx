import { Suspense } from "react";

import { PracticeSetup } from "@/components/PracticeSetup";
import { AppShell, PageHeader } from "@/components/app-shell";

export default function NewPracticePage() {
  return (
    <AppShell>
      <PageHeader
        titleKey="practiceSetup.title"
        descriptionKey="practiceSetup.description"
        showLiveBadge
      />
      <Suspense>
        <PracticeSetup />
      </Suspense>
    </AppShell>
  );
}
