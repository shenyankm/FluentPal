import { AdminResource } from "@/components/AdminResource";
import { AppShell, PageHeader } from "@/components/app-shell";

export default function AdminRubricsPage() {
  return (
    <AppShell>
      <PageHeader titleKey="admin.rubrics.title" descriptionKey="admin.rubrics.description" />
      <AdminResource titleKey="admin.rubrics.title" endpoint="/api/v1/admin/rubrics" />
    </AppShell>
  );
}
