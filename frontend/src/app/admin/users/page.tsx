import { AdminResource } from "@/components/AdminResource";
import { AppShell, PageHeader } from "@/components/app-shell";

export default function AdminUsersPage() {
  return (
    <AppShell>
      <PageHeader titleKey="admin.users.title" descriptionKey="admin.users.description" />
      <AdminResource titleKey="admin.users.title" endpoint="/api/v1/admin/users" writable={false} />
    </AppShell>
  );
}
