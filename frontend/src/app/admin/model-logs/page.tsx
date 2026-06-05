import { AdminResource } from "@/components/AdminResource";
import { AppShell, PageHeader } from "@/components/app-shell";

export default function AdminModelLogsPage() { return <AppShell><PageHeader title="Model logs" description="Track provider, model, status, latency, request IDs, and failures." /><AdminResource title="Model logs" endpoint="/api/v1/admin/model-logs" writable={false} /></AppShell>; }
