import { AdminModelSettings } from "@/components/AdminModelSettings";
import { AppShell, PageHeader } from "@/components/app-shell";

export default function AdminSettingsPage() {
  return (
    <AppShell>
      <PageHeader title="System settings" description="Configure model capabilities, provider fallback, and system toggles." />
      <AdminModelSettings />
    </AppShell>
  );
}
