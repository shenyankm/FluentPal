import { AdminResource } from "@/components/AdminResource";
import { AppShell, PageHeader } from "@/components/app-shell";

export default function AdminAnalyticsPage() { return <AppShell><PageHeader title="Analytics" description="Monitor users, sessions, corrections, reports, completion, and review activity." /><AdminResource title="Analytics" endpoint="/api/v1/admin/analytics" writable={false} /></AppShell>; }
