import { AdminResource } from "@/components/AdminResource";
import { AppShell, PageHeader } from "@/components/app-shell";

export default function AdminAnalyticsPage() {
  return (
    <AppShell>
      <PageHeader titleKey="admin.analytics.title" descriptionKey="admin.analytics.description" />
      <AdminResource
        titleKey="admin.analytics.title"
        endpoint="/api/v1/admin/analytics"
        writable={false}
      />
    </AppShell>
  );
}
