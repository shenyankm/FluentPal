import { ScenarioList } from "@/components/ScenarioList";
import { AppShell, PageHeader } from "@/components/app-shell";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";

export default function NewPracticePage() {
  return (
    <AppShell>
      <PageHeader title="Practice setup" description="Choose role, duration, difficulty, correction mode, and coach voice before starting." />
      <Card className="rounded-lg">
        <CardContent className="grid gap-3 md:grid-cols-4">
          {["Role: candidate", "Duration: 10m", "Correction: after turn", "Voice: default female"].map((item) => (
            <div key={item} className="flex items-center justify-between rounded-lg border bg-muted/35 p-3 text-sm">
              <span>{item}</span>
              <Badge variant="secondary">Default</Badge>
            </div>
          ))}
        </CardContent>
      </Card>
      <ScenarioList />
    </AppShell>
  );
}
