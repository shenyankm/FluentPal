import { AdminResource } from "@/components/AdminResource";
import { AppShell, PageHeader } from "@/components/app-shell";

export default function AdminPromptsPage() { return <AppShell><PageHeader title="Prompt management" description="Version realtime, correction, and report prompts." /><AdminResource title="Prompts" endpoint="/api/v1/admin/prompts" /></AppShell>; }
