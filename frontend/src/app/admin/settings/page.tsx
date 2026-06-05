import { AdminModelSettings } from "@/components/AdminModelSettings";
import { AppShell, PageHeader } from "@/components/app-shell";

export default function AdminSettingsPage() {
  return (
    <AppShell>
      <PageHeader titleKey="admin.settings.title" descriptionKey="admin.settings.description" />
      <AdminModelSettings />
    </AppShell>
  );
}
