import { AdminResource } from "@/components/AdminResource";
import { AppShell, PageHeader } from "@/components/app-shell";

export default function AdminUsersPage() { return <AppShell><PageHeader title="User management" description="Review account status, profile state, and moderation controls." /><AdminResource title="Users" endpoint="/api/v1/admin/users" writable={false} /></AppShell>; }
