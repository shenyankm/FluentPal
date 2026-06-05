"use client";

import { useState } from "react";
import { Save } from "lucide-react";

import { AppShell, PageHeader } from "@/components/app-shell";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Field, FieldGroup, FieldLabel } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectGroup, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { apiFetch } from "@/lib/api";

export default function ProfilePage() {
  const [targetLevel, setTargetLevel] = useState("B1");
  const [industry, setIndustry] = useState("Technology");
  const [message, setMessage] = useState("");

  async function save() {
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
    setMessage("Profile saved");
  }

  return (
    <AppShell>
      <PageHeader title="Profile" description="Learning level, goals, native language, industry, and accent preference." />
      <Card className="max-w-3xl rounded-lg">
        <CardHeader>
          <CardTitle>Learner profile</CardTitle>
          <CardDescription>Keep the practice coach aligned with your target level and work context.</CardDescription>
        </CardHeader>
        <CardContent>
          <FieldGroup>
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
              <FieldLabel htmlFor="industry">Industry</FieldLabel>
              <Input id="industry" value={industry} onChange={(event) => setIndustry(event.target.value)} />
            </Field>
            <Button onClick={() => void save()}>
              <Save data-icon="inline-start" />
              Save profile
            </Button>
            {message ? (
              <Alert>
                <AlertDescription>{message}</AlertDescription>
              </Alert>
            ) : null}
          </FieldGroup>
        </CardContent>
      </Card>
    </AppShell>
  );
}
