"use client";

import { useCallback, useEffect, useState } from "react";
import { AlertCircle, Save } from "lucide-react";

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { ScrollArea } from "@/components/ui/scroll-area";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { useI18n, type TranslationKey } from "@/i18n";
import { apiFetch } from "@/lib/api";

type ModelSetting = {
  id: string;
  capability: string;
  provider: string;
  model_name: string;
  enabled: boolean;
};

type ModelSettingsError = { message: string } | { key: TranslationKey };

const endpoint = "/api/v1/admin/settings";

function rowKey(row: ModelSetting) {
  return row.id || row.capability;
}

function draftMap(rows: ModelSetting[]) {
  return Object.fromEntries(rows.map((row) => [rowKey(row), row.model_name]));
}

function modelSettingsError(err: unknown, fallbackKey: TranslationKey): ModelSettingsError {
  return err instanceof Error ? { message: err.message } : { key: fallbackKey };
}

export function AdminModelSettings() {
  const { t } = useI18n();
  const [rows, setRows] = useState<ModelSetting[]>([]);
  const [drafts, setDrafts] = useState<Record<string, string>>({});
  const [error, setError] = useState<ModelSettingsError | null>(null);
  const [loading, setLoading] = useState(false);
  const [busyKey, setBusyKey] = useState<string | null>(null);
  const errorMessage = error ? ("message" in error ? error.message : t(error.key)) : null;

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await apiFetch<ModelSetting[]>(endpoint);
      setRows(data);
      setDrafts(draftMap(data));
    } catch (err) {
      setError(modelSettingsError(err, "adminModel.failedLoad"));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  function updateDraft(row: ModelSetting, value: string) {
    setDrafts((current) => ({ ...current, [rowKey(row)]: value }));
  }

  async function save(row: ModelSetting) {
    const key = rowKey(row);
    const modelName = (drafts[key] ?? "").trim();
    if (!modelName) {
      setError({ key: "adminModel.modelRequired" });
      return;
    }

    setBusyKey(key);
    setError(null);
    try {
      const params = new URLSearchParams({ capability: row.capability, model_name: modelName });
      await apiFetch(`${endpoint}?${params.toString()}`, { method: "PATCH" });
      await load();
    } catch (err) {
      setError(modelSettingsError(err, "adminModel.failedUpdate"));
    } finally {
      setBusyKey(null);
    }
  }

  return (
    <Card className="rounded-lg">
      <CardHeader>
        <CardTitle>{t("adminModel.title")}</CardTitle>
        <CardDescription>{t("adminModel.description")}</CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        {errorMessage ? (
          <Alert variant="destructive">
            <AlertCircle />
            <AlertTitle>{t("adminModel.requestFailed")}</AlertTitle>
            <AlertDescription>{errorMessage}</AlertDescription>
          </Alert>
        ) : null}
        <ScrollArea className="w-full">
          <Table className="min-w-[760px]">
            <TableHeader>
              <TableRow>
                <TableHead>{t("adminModel.capability")}</TableHead>
                <TableHead>{t("adminModel.provider")}</TableHead>
                <TableHead>{t("adminModel.model")}</TableHead>
                <TableHead>{t("adminModel.status")}</TableHead>
                <TableHead>{t("adminModel.actions")}</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {loading && rows.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={5} className="text-muted-foreground">
                    {t("adminModel.loading")}
                  </TableCell>
                </TableRow>
              ) : null}
              {rows.map((row) => {
                const key = rowKey(row);
                const draft = drafts[key] ?? "";
                const isBusy = busyKey === key;
                return (
                  <TableRow key={key}>
                    <TableCell className="font-mono text-xs">{row.capability}</TableCell>
                    <TableCell>{row.provider}</TableCell>
                    <TableCell>
                      <Input
                        aria-label={t("adminModel.modelAria", { capability: row.capability })}
                        value={draft}
                        onChange={(event) => updateDraft(row, event.target.value)}
                      />
                    </TableCell>
                    <TableCell>
                      <Badge variant={row.enabled ? "secondary" : "outline"}>
                        {row.enabled ? t("adminModel.enabled") : t("adminModel.disabled")}
                      </Badge>
                    </TableCell>
                    <TableCell>
                      <Button
                        aria-label={t("adminModel.saveAria", { capability: row.capability })}
                        disabled={isBusy || loading || !draft.trim()}
                        onClick={() => void save(row)}
                        size="sm"
                      >
                        <Save data-icon="inline-start" />
                        {t("adminModel.save")}
                      </Button>
                    </TableCell>
                  </TableRow>
                );
              })}
              {!loading && rows.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={5} className="text-muted-foreground">
                    {t("adminModel.noRows")}
                  </TableCell>
                </TableRow>
              ) : null}
            </TableBody>
          </Table>
        </ScrollArea>
      </CardContent>
    </Card>
  );
}
