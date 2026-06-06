import { AdminResource } from "@/components/AdminResource";
import { AppShell, PageHeader } from "@/components/app-shell";

export default function AdminSessionsPage() {
  return (
    <AppShell>
      <PageHeader titleKey="admin.sessions.title" descriptionKey="admin.sessions.description" />
      <AdminResource
        titleKey="admin.sessions.title"
        endpoint="/api/v1/admin/sessions"
        writable={false}
      />
    </AppShell>
  );
}
