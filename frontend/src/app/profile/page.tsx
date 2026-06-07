"use client";

import { useState } from "react";
import { Save } from "lucide-react";

import { AppShell, PageHeader } from "@/components/app-shell";
import { Alert, AlertDescription } from "@/components/ui/alert";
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

export default function ProfilePage() {
  const { t } = useI18n();
  const [targetLevel, setTargetLevel] = useState("B1");
  const [industry, setIndustry] = useState("Technology");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  async function save() {
    try {
      await apiFetch("/api/v1/me/profile", {
        method: "PATCH",
        body: JSON.stringify({
          native_language: "zh-CN",
          target_level: targetLevel,
          goals: ["Interview", "Meeting"],
          industry,
          accent_preference: "neutral",
          daily_minutes_goal: 20,
        }),
      });
      setError("");
      setMessage(t("profile.saved"));
    } catch {
      setMessage("");
      setError(t("profile.saveError"));
    }
  }

  return (
    <AppShell>
      <PageHeader titleKey="profile.title" descriptionKey="profile.description" />
      <Card className="max-w-3xl rounded-lg">
        <CardHeader>
          <CardTitle>{t("profile.cardTitle")}</CardTitle>
          <CardDescription>{t("profile.cardDescription")}</CardDescription>
        </CardHeader>
        <CardContent>
          <FieldGroup>
            <Field>
              <FieldLabel>{t("profile.targetLevel")}</FieldLabel>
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
              <FieldLabel htmlFor="industry">{t("profile.industry")}</FieldLabel>
              <Input
                id="industry"
                value={industry}
                onChange={(event) => setIndustry(event.target.value)}
              />
            </Field>
            <Button onClick={() => void save()}>
              <Save data-icon="inline-start" />
              {t("profile.saveProfile")}
            </Button>
            {message ? (
              <Alert>
                <AlertDescription>{message}</AlertDescription>
              </Alert>
            ) : null}
            {error ? (
              <Alert variant="destructive">
                <AlertDescription>{error}</AlertDescription>
              </Alert>
            ) : null}
          </FieldGroup>
        </CardContent>
      </Card>
    </AppShell>
  );
}
