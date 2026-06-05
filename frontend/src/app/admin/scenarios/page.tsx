import { AdminResource } from "@/components/AdminResource";
import { AppShell, PageHeader } from "@/components/app-shell";

export default function AdminScenariosPage() { return <AppShell><PageHeader title="Scenario management" description="Create, edit, and deactivate speaking scenarios." /><AdminResource title="Scenarios" endpoint="/api/v1/admin/scenarios" /></AppShell>; }
