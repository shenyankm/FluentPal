import { AdminModelSettings } from "@/components/AdminModelSettings";
import { AppShell, PageHeader } from "@/components/app-shell";

export default function AdminSettingsPage() {
  return (
    <AppShell>
      <PageHeader title="System settings" description="Edit active model assignments for each capability." />
      <AdminModelSettings />
    </AppShell>
  );
}
