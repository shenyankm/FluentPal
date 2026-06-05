import { AdminResource } from "@/components/AdminResource";
import { AppShell, PageHeader } from "@/components/app-shell";

export default function AdminPromptsPage() {
  return (
    <AppShell>
      <PageHeader titleKey="admin.prompts.title" descriptionKey="admin.prompts.description" />
      <AdminResource titleKey="admin.prompts.title" endpoint="/api/v1/admin/prompts" />
    </AppShell>
  );
}
