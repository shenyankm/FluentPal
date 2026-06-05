import { AdminResource } from "@/components/AdminResource";
import { AppShell, PageHeader } from "@/components/app-shell";

export default function AdminRubricsPage() { return <AppShell><PageHeader title="Rubric management" description="Maintain scoring dimensions and scenario weights." /><AdminResource title="Rubrics" endpoint="/api/v1/admin/rubrics" /></AppShell>; }
