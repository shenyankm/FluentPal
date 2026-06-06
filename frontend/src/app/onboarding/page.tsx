"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { ArrowRight } from "lucide-react";

import { AppShell, PageHeader } from "@/components/app-shell";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Field, FieldGroup, FieldLabel } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectGroup,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { useI18n } from "@/i18n";
import { apiFetch } from "@/lib/api";

export default function OnboardingPage() {
  const router = useRouter();
  const { t } = useI18n();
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
      <PageHeader titleKey="onboarding.title" descriptionKey="onboarding.description" />
      <Card className="max-w-4xl rounded-lg">
        <CardHeader>
          <CardTitle>{t("onboarding.cardTitle")}</CardTitle>
          <CardDescription>{t("onboarding.cardDescription")}</CardDescription>
        </CardHeader>
        <CardContent>
          <FieldGroup className="md:grid md:grid-cols-3">
            <Field>
              <FieldLabel>{t("onboarding.targetLevel")}</FieldLabel>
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
              <FieldLabel>{t("onboarding.goal")}</FieldLabel>
              <Select value={goal} onValueChange={(value) => value && setGoal(value)}>
                <SelectTrigger className="w-full">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectGroup>
                    {[
                      ["Interview", t("onboarding.goal.interview")],
                      ["Meeting", t("onboarding.goal.meeting")],
                      ["Travel", t("onboarding.goal.travel")],
                      ["Ordering", t("onboarding.goal.ordering")],
                    ].map(([value, label]) => (
                      <SelectItem key={value} value={value}>
                        {label}
                      </SelectItem>
                    ))}
                  </SelectGroup>
                </SelectContent>
              </Select>
            </Field>
            <Field>
              <FieldLabel htmlFor="daily-minutes">{t("onboarding.dailyMinutes")}</FieldLabel>
              <Input
                id="daily-minutes"
                type="number"
                value={dailyMinutesGoal}
                onChange={(event) => setDailyMinutesGoal(Number(event.target.value))}
              />
            </Field>
            <Button
              className="md:col-span-3 md:w-fit"
              disabled={saving}
              onClick={() => void save()}
            >
              {t("onboarding.save")}
              <ArrowRight data-icon="inline-end" />
            </Button>
          </FieldGroup>
        </CardContent>
      </Card>
    </AppShell>
  );
}
