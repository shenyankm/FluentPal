import { AdminResource } from "@/components/AdminResource";
import { AppShell, PageHeader } from "@/components/app-shell";

export default function AdminPhrasesPage() {
  return (
    <AppShell>
      <PageHeader titleKey="admin.phrases.title" descriptionKey="admin.phrases.description" />
      <AdminResource titleKey="admin.phrases.title" endpoint="/api/v1/admin/phrases" />
    </AppShell>
  );
}
