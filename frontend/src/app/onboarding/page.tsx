"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { ArrowRight } from "lucide-react";

import { AppShell, PageHeader } from "@/components/app-shell";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Field, FieldGroup, FieldLabel } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectGroup, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { apiFetch } from "@/lib/api";

export default function OnboardingPage() {
  const router = useRouter();
  const [targetLevel, setTargetLevel] = useState("B1");
  const [goal, setGoal] = useState("Interview");
  const [dailyMinutesGoal, setDailyMinutesGoal] = useState(20);
  const [saving, setSaving] = useState(false);

  async function save() {
    setSaving(true);
    await apiFetch("/api/v1/me/profile", {
      method: "PATCH",
      body: JSON.stringify({
        native_language: "zh-CN",
        target_level: targetLevel,
        goals: [goal],
        industry: "General",
        accent_preference: "neutral",
        daily_minutes_goal: dailyMinutesGoal,
      }),
    });
    router.push("/dashboard");
  }

  return (
    <AppShell>
      <PageHeader title="Onboarding" description="Set your target level, scenarios, daily goal, native language, and accent preference." />
      <Card className="max-w-4xl rounded-lg">
        <CardHeader>
          <CardTitle>Build your practice plan</CardTitle>
          <CardDescription>These defaults can be changed later in profile and settings.</CardDescription>
        </CardHeader>
        <CardContent>
          <FieldGroup className="md:grid md:grid-cols-3">
            <Field>
              <FieldLabel>Target level</FieldLabel>
              <Select value={targetLevel} onValueChange={(value) => value && setTargetLevel(value)}>
                <SelectTrigger className="w-full">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectGroup>
                    {["A2", "B1", "B2", "C1"].map((level) => (
                      <SelectItem key={level} value={level}>
                        {level}
                      </SelectItem>
                    ))}
                  </SelectGroup>
                </SelectContent>
              </Select>
            </Field>
            <Field>
              <FieldLabel>Goal</FieldLabel>
              <Select value={goal} onValueChange={(value) => value && setGoal(value)}>
                <SelectTrigger className="w-full">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectGroup>
                    {["Interview", "Meeting", "Travel", "Ordering"].map((item) => (
                      <SelectItem key={item} value={item}>
                        {item}
                      </SelectItem>
                    ))}
                  </SelectGroup>
                </SelectContent>
              </Select>
            </Field>
            <Field>
              <FieldLabel htmlFor="daily-minutes">Daily minutes</FieldLabel>
              <Input id="daily-minutes" type="number" value={dailyMinutesGoal} onChange={(event) => setDailyMinutesGoal(Number(event.target.value))} />
            </Field>
            <Button className="md:col-span-3 md:w-fit" disabled={saving} onClick={() => void save()}>
              Save learning profile
              <ArrowRight data-icon="inline-end" />
            </Button>
          </FieldGroup>
        </CardContent>
      </Card>
    </AppShell>
  );
}
