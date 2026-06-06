"use client";

import { useState } from "react";
import { Save } from "lucide-react";

import { LanguageSwitcher } from "@/components/LanguageSwitcher";
import { AppShell, PageHeader } from "@/components/app-shell";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Field,
  FieldContent,
  FieldDescription,
  FieldGroup,
  FieldLabel,
  FieldTitle,
} from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectGroup,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Switch } from "@/components/ui/switch";
import { useI18n } from "@/i18n";
import { apiFetch } from "@/lib/api";

export default function SettingsPage() {
  const { locale, t } = useI18n();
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
        ui_language: locale,
      }),
    });
    setMessage(t("settings.saved"));
  }

  return (
    <AppShell>
      <PageHeader titleKey="settings.title" descriptionKey="settings.description" />
      <Card className="max-w-3xl rounded-lg">
        <CardHeader>
          <CardTitle>{t("settings.cardTitle")}</CardTitle>
          <CardDescription>{t("settings.cardDescription")}</CardDescription>
        </CardHeader>
        <CardContent>
          <FieldGroup>
            <Field orientation="horizontal">
              <Switch
                checked={saveAudio}
                onCheckedChange={(checked) => setSaveAudio(Boolean(checked))}
              />
              <FieldContent>
                <FieldTitle>{t("settings.saveAudio.title")}</FieldTitle>
                <FieldDescription>{t("settings.saveAudio.description")}</FieldDescription>
              </FieldContent>
            </Field>
            <Field>
              <FieldLabel>{t("settings.correctionMode")}</FieldLabel>
              <Select
                value={correctionMode}
                onValueChange={(value) => value && setCorrectionMode(value)}
              >
                <SelectTrigger className="w-full">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectGroup>
                    {[
                      ["off", t("settings.mode.off")],
                      ["live_light", t("settings.mode.liveLight")],
                      ["after_turn", t("settings.mode.afterTurn")],
                      ["after_session", t("settings.mode.afterSession")],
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
              <FieldLabel htmlFor="coach-voice">{t("settings.coachVoice")}</FieldLabel>
              <Input
                id="coach-voice"
                value={preferredVoice}
                onChange={(event) => setPreferredVoice(event.target.value)}
              />
            </Field>
            <Field>
              <FieldLabel>{t("common.language")}</FieldLabel>
              <LanguageSwitcher />
            </Field>
            <Button onClick={() => void save()}>
              <Save data-icon="inline-start" />
              {t("settings.saveSettings")}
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
