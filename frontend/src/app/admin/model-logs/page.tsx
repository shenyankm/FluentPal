import { AdminResource } from "@/components/AdminResource";
import { AppShell, PageHeader } from "@/components/app-shell";

export default function AdminModelLogsPage() {
  return (
    <AppShell>
      <PageHeader titleKey="admin.modelLogs.title" descriptionKey="admin.modelLogs.description" />
      <AdminResource
        titleKey="admin.modelLogs.title"
        endpoint="/api/v1/admin/model-logs"
        writable={false}
      />
    </AppShell>
  );
}
