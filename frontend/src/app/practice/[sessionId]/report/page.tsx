import { ReportView } from "@/components/ReportView";
import { AppShell, PageHeader } from "@/components/app-shell";

export default function PracticeReportPage() {
  return (
    <AppShell>
      <PageHeader title="Session report" description="Scores, CEFR estimate, transcript, top corrections, recommended phrases, and next actions." />
      <ReportView />
    </AppShell>
  );
}
