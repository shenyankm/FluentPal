"use client";

import { useCallback, useEffect, useState } from "react";
import { AlertCircle, Edit3, Plus, Trash2 } from "lucide-react";

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardAction,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Field, FieldDescription, FieldGroup, FieldLabel } from "@/components/ui/field";
import { ScrollArea } from "@/components/ui/scroll-area";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Textarea } from "@/components/ui/textarea";
import { useI18n, type TranslationKey } from "@/i18n";
import { apiFetch } from "@/lib/api";

type Row = Record<string, unknown> & { id: string };
type ResourceError = { message: string } | { key: TranslationKey };

const defaultPayloads: Record<string, Record<string, unknown>> = {
  "/api/v1/admin/scenarios": {
    slug: "new-scenario",
    title: "New Scenario",
    description: "Practice a focused speaking scenario.",
    level: "B1",
    ai_role: "English coach",
    user_role: "learner",
    goals: ["speak clearly"],
    opening_message: "Let's begin.",
    is_active: true,
  },
  "/api/v1/admin/prompts": {
    name: "New Prompt",
    prompt_type: "correction",
    version: 1,
    content: "Return structured coaching JSON.",
    is_active: true,
  },
  "/api/v1/admin/rubrics": {
    scenario_id: null,
    title: "New Rubric",
    description: "Scores pronunciation, fluency, grammar, vocabulary, and interaction.",
    is_active: true,
  },
  "/api/v1/admin/phrases": {
    scenario_id: "",
    text: "Let me clarify that.",
    translation: "让我澄清一下。",
    usage_note: "Useful for clarification.",
    tags: ["clarification"],
  },
};

function prettyJson(value: unknown) {
  return JSON.stringify(value, null, 2);
}

function resourceError(err: unknown, fallbackKey: TranslationKey): ResourceError {
  return err instanceof Error ? { message: err.message } : { key: fallbackKey };
}

export function AdminResource({
  title,
  titleKey,
  endpoint,
  writable = true,
}: {
  title?: string;
  titleKey?: TranslationKey;
  endpoint: string;
  writable?: boolean;
}) {
  const { t } = useI18n();
  const [rows, setRows] = useState<Row[]>([]);
  const [error, setError] = useState<ResourceError | null>(null);
  const [selected, setSelected] = useState<Row | null>(null);
  const [draft, setDraft] = useState(prettyJson(defaultPayloads[endpoint] ?? {}));
  const [busy, setBusy] = useState(false);
  const errorMessage = error ? ("message" in error ? error.message : t(error.key)) : null;

  const load = useCallback(async () => {
    await apiFetch<Row[] | Row>(endpoint)
      .then((data) => setRows(Array.isArray(data) ? data : [data]))
      .catch((err) => setError(resourceError(err, "admin.resource.failedToLoad")));
  }, [endpoint]);

  useEffect(() => {
    void load();
    setDraft(prettyJson(defaultPayloads[endpoint] ?? {}));
    setSelected(null);
  }, [endpoint, load]);

  function edit(row: Row) {
    setSelected(row);
    setDraft(prettyJson(row));
  }

  function createNew() {
    setSelected(null);
    setDraft(prettyJson(defaultPayloads[endpoint] ?? {}));
  }

  async function save() {
    setBusy(true);
    setError(null);
    try {
      let parsed: Record<string, unknown>;
      try {
        parsed = JSON.parse(draft) as Record<string, unknown>;
      } catch {
        setError({ key: "admin.resource.invalidRequest" });
        return;
      }
      const url = selected ? `${endpoint}/${selected.id}` : endpoint;
      await apiFetch(url, {
        method: selected ? "PATCH" : "POST",
        body: JSON.stringify(parsed),
      });
      await load();
      createNew();
    } catch (err) {
      setError(resourceError(err, "admin.resource.invalidRequest"));
    } finally {
      setBusy(false);
    }
  }

  async function remove(row: Row) {
    setBusy(true);
    setError(null);
    try {
      await apiFetch(`${endpoint}/${row.id}`, { method: "DELETE" });
      await load();
    } catch (err) {
      setError(resourceError(err, "admin.resource.invalidRequest"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card className="rounded-lg">
      <CardHeader>
        <CardTitle>{titleKey ? t(titleKey) : title}</CardTitle>
        <CardDescription>{t("admin.resource.description")}</CardDescription>
        <CardAction>
          {writable ? (
            <Button onClick={createNew}>
              <Plus data-icon="inline-start" />
              {t("admin.resource.new")}
            </Button>
          ) : null}
        </CardAction>
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        {errorMessage ? (
          <Alert variant="destructive">
            <AlertCircle />
            <AlertTitle>{t("admin.resource.requestFailed")}</AlertTitle>
            <AlertDescription>{errorMessage}</AlertDescription>
          </Alert>
        ) : null}
        {writable ? (
          <div className="rounded-lg border bg-muted/35 p-4">
            <FieldGroup>
              <Field>
                <FieldLabel htmlFor={`${endpoint}-payload`}>
                  {selected
                    ? t("admin.resource.editing", { id: selected.id })
                    : t("admin.resource.createNewItem")}
                </FieldLabel>
                <FieldDescription>{t("admin.resource.payloadDescription")}</FieldDescription>
                <Textarea
                  id={`${endpoint}-payload`}
                  className="min-h-56 font-mono text-xs"
                  value={draft}
                  onChange={(event) => setDraft(event.target.value)}
                />
              </Field>
            </FieldGroup>
            <div className="mt-3 flex gap-2">
              <Button disabled={busy} onClick={() => void save()}>
                <Edit3 data-icon="inline-start" />
                {selected ? t("admin.resource.saveChanges") : t("admin.resource.create")}
              </Button>
              {selected ? (
                <Button variant="outline" disabled={busy} onClick={createNew}>
                  {t("admin.resource.cancel")}
                </Button>
              ) : null}
            </div>
          </div>
        ) : null}
        <ScrollArea className="w-full">
          <Table className="min-w-[720px]">
            <TableHeader>
              <TableRow>
                <TableHead>ID</TableHead>
                <TableHead>{t("admin.resource.primary")}</TableHead>
                <TableHead>{t("admin.resource.status")}</TableHead>
                <TableHead>{t("admin.resource.updated")}</TableHead>
                {writable ? <TableHead>{t("admin.resource.actions")}</TableHead> : null}
              </TableRow>
            </TableHeader>
            <TableBody>
              {rows.map((row) => (
                <TableRow key={row.id}>
                  <TableCell className="max-w-40 truncate font-mono text-xs">{row.id}</TableCell>
                  <TableCell>
                    {String(
                      row.title ??
                        row.name ??
                        row.email ??
                        row.capability ??
                        row.model_name ??
                        t("admin.resource.item"),
                    )}
                  </TableCell>
                  <TableCell>
                    <Badge
                      variant={
                        String(row.status ?? row.enabled ?? row.is_active ?? "active").includes(
                          "false",
                        )
                          ? "outline"
                          : "secondary"
                      }
                    >
                      {String(row.status ?? row.enabled ?? row.is_active ?? "active")}
                    </Badge>
                  </TableCell>
                  <TableCell>{String(row.created_at ?? "-")}</TableCell>
                  {writable ? (
                    <TableCell>
                      <div className="flex gap-2">
                        <Button variant="outline" size="sm" onClick={() => edit(row)}>
                          <Edit3 data-icon="inline-start" />
                          {t("admin.resource.edit")}
                        </Button>
                        <Button
                          variant="destructive"
                          size="sm"
                          disabled={busy}
                          onClick={() => void remove(row)}
                        >
                          <Trash2 data-icon="inline-start" />
                          {t("admin.resource.delete")}
                        </Button>
                      </div>
                    </TableCell>
                  ) : null}
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </ScrollArea>
      </CardContent>
    </Card>
  );
}
