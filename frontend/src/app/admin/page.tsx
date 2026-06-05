import Link from "next/link";
import { Activity, Bot, Database, HeartPulse, Settings, Shield, Users } from "lucide-react";

import { AppShell, PageHeader } from "@/components/app-shell";
import { MetricCard } from "@/components/metric-card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

const adminLinks = [
  { href: "/admin/scenarios", label: "Scenarios", icon: Database },
  { href: "/admin/prompts", label: "Prompts", icon: Bot },
  { href: "/admin/users", label: "Users", icon: Users },
  { href: "/admin/settings", label: "Settings", icon: Settings },
];

export default function AdminPage() {
  return (
    <AppShell>
      <PageHeader title="Admin overview" description="Operate scenarios, prompts, rubrics, phrases, users, sessions, model logs, analytics, and settings." />
      <div className="grid gap-3 md:grid-cols-4">
        <MetricCard label="Scenarios" value="3" detail="Seeded V1 scenes" icon={Database} animated />
        <MetricCard label="Prompts" value="3" detail="Realtime, correction, report" icon={Bot} accent="accent" animated />
        <MetricCard label="Models" value="3" detail="Realtime, correction, report" icon={Activity} accent="neutral" animated />
        <MetricCard label="Health" value="OK" detail="Ready for review" icon={HeartPulse} accent="correction" />
      </div>
      <Card className="rounded-lg">
        <CardHeader>
          <CardTitle>Admin workbench</CardTitle>
          <CardDescription>Stable CRUD surfaces with low-distraction controls.</CardDescription>
        </CardHeader>
        <CardContent className="grid gap-3 md:grid-cols-4">
          {adminLinks.map((item) => {
            const Icon = item.icon;
            return (
              <Button key={item.href} variant="outline" className="h-auto justify-start p-3" nativeButton={false} render={<Link href={item.href} />}>
                <Icon data-icon="inline-start" />
                {item.label}
                <Badge variant="secondary" className="ml-auto">
                  Open
                </Badge>
              </Button>
            );
          })}
          <Button variant="outline" className="h-auto justify-start p-3" nativeButton={false} render={<Link href="/admin/analytics" />}>
            <Shield data-icon="inline-start" />
            Analytics
            <Badge variant="secondary" className="ml-auto">
              Open
            </Badge>
          </Button>
        </CardContent>
      </Card>
    </AppShell>
  );
}
