import { AdminResource } from "@/components/AdminResource";
import { AppShell, PageHeader } from "@/components/app-shell";

export default function AdminPhrasesPage() { return <AppShell><PageHeader title="Phrase management" description="Maintain scenario phrases, translations, usage notes, and tags." /><AdminResource title="Phrases" endpoint="/api/v1/admin/phrases" /></AppShell>; }
