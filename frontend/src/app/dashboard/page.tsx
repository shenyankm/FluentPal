import Link from "next/link";
import { BookOpen, CheckCircle2, Flame, Mic, Play, TrendingUp } from "lucide-react";

import { AppShell, PageHeader } from "@/components/app-shell";
import { MetricCard } from "@/components/metric-card";
import { Badge } from "@/components/ui/badge";
import { BorderBeam } from "@/components/ui/border-beam";
import { Button } from "@/components/ui/button";
import { Card, CardAction, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress, ProgressLabel } from "@/components/ui/progress";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";

export default function DashboardPage() {
  return (
    <AppShell>
      <PageHeader
        title="Learning dashboard"
        description="Daily speaking tasks, score trend, recommended scenarios, and review queue."
        action={
          <Button nativeButton={false} render={<Link href="/scenarios" />}>
            <Play data-icon="inline-start" />
            Start practice
          </Button>
        }
      />
      <div className="grid gap-3 md:grid-cols-4">
        <MetricCard label="Today" value="20m" detail="Daily training target" icon={Mic} trend="+18%" progress={72} animated />
        <MetricCard label="Score" value="78" detail="Latest practice report" icon={TrendingUp} trend="+6%" progress={78} animated />
        <MetricCard label="Tasks" value="3" detail="Reviews due" icon={CheckCircle2} accent="correction" animated />
        <MetricCard label="Streak" value="12" detail="Practice days" icon={Flame} accent="accent" animated />
      </div>
      <div className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_380px]">
        <Tabs defaultValue="path" className="min-w-0">
          <TabsList>
            <TabsTrigger value="path">Recommended path</TabsTrigger>
            <TabsTrigger value="trend">Score trend</TabsTrigger>
            <TabsTrigger value="review">Review queue</TabsTrigger>
          </TabsList>
          <TabsContent value="path">
            <Card className="relative rounded-lg">
              <BorderBeam size={180} duration={12} colorFrom="#22d3ee" colorTo="#0f766e" />
              <CardHeader>
                <CardTitle>Interview Confidence Path</CardTitle>
                <CardDescription>Introductions, STAR answers, corrected sentence review, and follow-up drills.</CardDescription>
                <CardAction>
                  <Badge>B1</Badge>
                </CardAction>
              </CardHeader>
              <CardContent className="grid gap-3 md:grid-cols-3">
                {["Self introduction", "Project example", "Follow-up clarity"].map((item, index) => (
                  <div key={item} className="rounded-lg border bg-muted/35 p-3">
                    <p className="text-sm font-medium">{item}</p>
                    <Progress value={[90, 62, 35][index]}>
                      <span className="ml-auto text-sm text-muted-foreground tabular-nums">{[90, 62, 35][index]}%</span>
                    </Progress>
                  </div>
                ))}
              </CardContent>
            </Card>
          </TabsContent>
          <TabsContent value="trend">
            <Card className="rounded-lg">
              <CardHeader>
                <CardTitle>Score trend</CardTitle>
                <CardDescription>Latest report scores across recent sessions.</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="flex h-44 items-end gap-3">
                  {[62, 68, 72, 78, 74, 81, 84].map((value) => (
                    <div key={value} className="flex flex-1 flex-col items-center gap-2">
                      <div className="w-full rounded-t-lg bg-primary" style={{ height: `${Math.round(value * 1.55)}px` }} />
                      <span className="text-xs text-muted-foreground">{value}</span>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </TabsContent>
          <TabsContent value="review">
            <Card className="rounded-lg">
              <CardHeader>
                <CardTitle>Review queue</CardTitle>
                <CardDescription>Corrections and phrases due today.</CardDescription>
              </CardHeader>
              <CardContent className="flex flex-col gap-3">
                {["want to improve", "a concrete example", "team projects"].map((item) => (
                  <div key={item} className="flex items-center justify-between rounded-lg border p-3">
                    <span>{item}</span>
                    <Badge variant="secondary">Due</Badge>
                  </div>
                ))}
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
        <Card className="rounded-lg bg-sidebar text-sidebar-foreground">
          <CardHeader>
            <CardTitle>Insight</CardTitle>
            <CardDescription className="text-sidebar-foreground/70">Your fluency improves when you speak at least 15 minutes per session.</CardDescription>
          </CardHeader>
          <CardContent className="flex flex-col gap-4">
            {[
              ["Fluency", 74],
              ["Grammar", 79],
              ["Vocabulary", 80],
            ].map(([label, value]) => (
              <Progress key={label} value={Number(value)}>
                <ProgressLabel>{label}</ProgressLabel>
                <span className="ml-auto text-sm text-sidebar-foreground/70 tabular-nums">{value}%</span>
              </Progress>
            ))}
            <Button className="bg-sidebar-primary text-sidebar-primary-foreground hover:bg-sidebar-primary/85" nativeButton={false} render={<Link href="/practice/new" />}>
              <BookOpen data-icon="inline-start" />
              Continue plan
            </Button>
          </CardContent>
        </Card>
      </div>
    </AppShell>
  );
}
