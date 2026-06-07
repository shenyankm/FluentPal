"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ExternalLink } from "lucide-react";

import { AppShell, PageHeader } from "@/components/app-shell";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { useI18n } from "@/i18n";
import { history } from "@/lib/api";
import type { PracticeSession } from "@/types/api";

export default function HistoryPage() {
  const { t } = useI18n();
  const [items, setItems] = useState<PracticeSession[]>([]);
  const [loadError, setLoadError] = useState(false);

  useEffect(() => {
    history()
      .then((sessions) => {
        setItems(sessions);
        setLoadError(false);
      })
      .catch(() => setLoadError(true));
  }, []);

  return (
    <AppShell>
      <PageHeader titleKey="history.title" descriptionKey="history.description" showLiveBadge />
      <Card className="rounded-lg">
        <CardHeader>
          <CardTitle>{t("history.sessions.title")}</CardTitle>
          <CardDescription>{t("history.sessions.description")}</CardDescription>
        </CardHeader>
        <CardContent>
          {loadError ? (
            <Alert variant="destructive" className="mb-4">
              <AlertDescription>{t("history.loadError")}</AlertDescription>
            </Alert>
          ) : null}
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>{t("history.columns.role")}</TableHead>
                <TableHead>{t("history.columns.status")}</TableHead>
                <TableHead>{t("history.columns.created")}</TableHead>
                <TableHead>{t("history.columns.report")}</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {items.map((item) => (
                <TableRow key={item.id}>
                  <TableCell>{item.ai_role}</TableCell>
                  <TableCell>
                    <Badge variant="secondary">{item.status}</Badge>
                  </TableCell>
                  <TableCell>{new Date(item.created_at).toLocaleString()}</TableCell>
                  <TableCell>
                    <Button
                      variant="outline"
                      size="sm"
                      nativeButton={false}
                      render={<Link href={`/practice/${item.id}/report`} />}
                    >
                      <ExternalLink data-icon="inline-start" />
                      {t("history.open")}
                    </Button>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
          {!loadError && !items.length ? (
            <p className="mt-4 text-sm text-muted-foreground">{t("history.empty")}</p>
          ) : null}
        </CardContent>
      </Card>
    </AppShell>
  );
}
