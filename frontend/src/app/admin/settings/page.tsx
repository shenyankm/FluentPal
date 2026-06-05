import { AdminResource } from "@/components/AdminResource";
import { AppShell, PageHeader } from "@/components/app-shell";

export default function AdminSettingsPage() { return <AppShell><PageHeader title="System settings" description="Configure model capabilities, provider fallback, and system toggles." /><AdminResource title="Model settings" endpoint="/api/v1/admin/settings" /></AppShell>; }
