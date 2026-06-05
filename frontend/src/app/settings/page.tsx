"use client";

import { useState } from "react";
import { Save } from "lucide-react";

import { AppShell, PageHeader } from "@/components/app-shell";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Field, FieldContent, FieldDescription, FieldGroup, FieldLabel, FieldTitle } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectGroup, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Switch } from "@/components/ui/switch";
import { apiFetch } from "@/lib/api";

export default function SettingsPage() {
  const [saveAudio, setSaveAudio] = useState(true);
  const [correctionMode, setCorrectionMode] = useState("after_turn");
  const [preferredVoice, setPreferredVoice] = useState("default_female");
  const [message, setMessage] = useState("");

  async function save() {
    await apiFetch("/api/v1/me/settings", {
      method: "PATCH",
      body: JSON.stringify({
        save_audio: saveAudio,
        correction_mode: correctionMode,
        preferred_voice: preferredVoice,
        ui_language: "zh-CN",
      }),
    });
    setMessage("Settings saved");
  }

  return (
    <AppShell>
      <PageHeader title="Settings" description="Microphone test, privacy, audio saving, correction timing, account security, and UI language." />
      <Card className="max-w-3xl rounded-lg">
        <CardHeader>
          <CardTitle>Practice settings</CardTitle>
          <CardDescription>Configure correction behavior and recording preferences.</CardDescription>
        </CardHeader>
        <CardContent>
          <FieldGroup>
            <Field orientation="horizontal">
              <Switch checked={saveAudio} onCheckedChange={(checked) => setSaveAudio(Boolean(checked))} />
              <FieldContent>
                <FieldTitle>Save audio recordings</FieldTitle>
                <FieldDescription>Keep session recordings available in reports.</FieldDescription>
              </FieldContent>
            </Field>
            <Field>
              <FieldLabel>Correction mode</FieldLabel>
              <Select value={correctionMode} onValueChange={(value) => value && setCorrectionMode(value)}>
                <SelectTrigger className="w-full">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectGroup>
                    {["off", "live_light", "after_turn", "after_session"].map((item) => (
                      <SelectItem key={item} value={item}>
                        {item}
                      </SelectItem>
                    ))}
                  </SelectGroup>
                </SelectContent>
              </Select>
            </Field>
            <Field>
              <FieldLabel htmlFor="coach-voice">Coach voice</FieldLabel>
              <Input id="coach-voice" value={preferredVoice} onChange={(event) => setPreferredVoice(event.target.value)} />
            </Field>
            <Button onClick={() => void save()}>
              <Save data-icon="inline-start" />
              Save settings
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
