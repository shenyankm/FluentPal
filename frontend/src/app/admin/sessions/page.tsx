import { AdminResource } from "@/components/AdminResource";
import { AppShell, PageHeader } from "@/components/app-shell";

export default function AdminSessionsPage() { return <AppShell><PageHeader title="Session QA" description="Inspect anonymized sessions, transcripts, reports, and model failures." /><AdminResource title="Sessions" endpoint="/api/v1/admin/sessions" writable={false} /></AppShell>; }
