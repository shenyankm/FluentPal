import { ReportView } from "@/components/ReportView";
import { AppShell, PageHeader } from "@/components/app-shell";

export default function PracticeReportPage() {
  return (
    <AppShell>
      <PageHeader titleKey="report.title" descriptionKey="report.description" />
      <ReportView />
    </AppShell>
  );
}
