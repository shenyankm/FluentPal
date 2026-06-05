"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ExternalLink } from "lucide-react";

import { AppShell, PageHeader } from "@/components/app-shell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { history } from "@/lib/api";
import type { PracticeSession } from "@/types/api";

export default function HistoryPage() {
  const [items, setItems] = useState<PracticeSession[]>([]);

  useEffect(() => {
    history().then(setItems).catch(() => undefined);
  }, []);

  return (
    <AppShell>
      <PageHeader title="Practice history" description="Review past sessions, transcripts, recordings, and reports." />
      <Card className="rounded-lg">
        <CardHeader>
          <CardTitle>Sessions</CardTitle>
          <CardDescription>Open a report to review transcript and recordings.</CardDescription>
        </CardHeader>
        <CardContent>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Role</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Created</TableHead>
                <TableHead>Report</TableHead>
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
                    <Button variant="outline" size="sm" nativeButton={false} render={<Link href={`/practice/${item.id}/report`} />}>
                      <ExternalLink data-icon="inline-start" />
                      Open
                    </Button>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
          {!items.length ? <p className="mt-4 text-sm text-muted-foreground">No history yet. Complete a practice session first.</p> : null}
        </CardContent>
      </Card>
    </AppShell>
  );
}
