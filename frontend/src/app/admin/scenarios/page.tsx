import { AdminResource } from "@/components/AdminResource";
import { AppShell, PageHeader } from "@/components/app-shell";

export default function AdminScenariosPage() {
  return (
    <AppShell>
      <PageHeader titleKey="admin.scenarios.title" descriptionKey="admin.scenarios.description" />
      <AdminResource titleKey="admin.scenarios.title" endpoint="/api/v1/admin/scenarios" />
    </AppShell>
  );
}
