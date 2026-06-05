"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { ClipboardCheck, Languages, ListChecks, Star, Volume2 } from "lucide-react";

import { MetricCard } from "@/components/metric-card";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress, ProgressLabel } from "@/components/ui/progress";
import { ScrollArea } from "@/components/ui/scroll-area";
import { mediaUrl, sessionAudioAssets, sessionReport, sessionTurns } from "@/lib/api";
import type { AudioAsset, Report, Turn } from "@/types/api";

export function ReportView() {
  const params = useParams<{ sessionId: string }>();
  const [report, setReport] = useState<Report | null>(null);
  const [turns, setTurns] = useState<Turn[]>([]);
  const [audioAssets, setAudioAssets] = useState<AudioAsset[]>([]);

  useEffect(() => {
    if (params.sessionId === "demo-session") {
      setReport({
        id: "demo-report",
        session_id: "demo-session",
        overall_score: 78,
        cefr_estimate: "B1",
        dimension_scores: { pronunciation: 76, fluency: 74, grammar: 79, vocabulary: 80, interaction: 82 },
        summary_zh: "本次练习完成了主要表达任务，需要减少停顿并提升表达自然度。",
        summary_en: "You completed the main task and can improve natural phrasing.",
        strengths: ["Clear intent", "Good interaction"],
        weaknesses: ["Grammar slips", "Hesitation"],
        top_corrections: [],
        recommended_phrases: ["Let me give you a concrete example."],
        next_actions: ["Review corrected sentences"],
      });
      return;
    }
    sessionReport(params.sessionId).then(setReport).catch(() => undefined);
    sessionTurns(params.sessionId).then(setTurns).catch(() => undefined);
    sessionAudioAssets(params.sessionId).then(setAudioAssets).catch(() => undefined);
  }, [params.sessionId]);

  if (!report) {
    return (
      <Card className="rounded-lg">
        <CardContent>Generating report...</CardContent>
      </Card>
    );
  }

  return (
    <div className="flex flex-col gap-4">
      <div className="grid gap-3 md:grid-cols-4">
        <MetricCard label="Overall" value={String(report.overall_score)} detail="Quantified session score" icon={Star} progress={report.overall_score} animated />
        <MetricCard label="CEFR" value={report.cefr_estimate} detail="Estimated speaking level" icon={Languages} accent="accent" />
        <MetricCard label="Strengths" value={String(report.strengths.length)} detail="Positive signals" icon={ClipboardCheck} animated />
        <MetricCard label="Next tasks" value={String(report.next_actions.length)} detail="Follow-up plan" icon={ListChecks} accent="neutral" animated />
      </div>
      <Card className="rounded-lg">
        <CardHeader>
          <CardTitle>Summary</CardTitle>
          <CardDescription>{report.cefr_estimate} speaking session report</CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col gap-2 text-muted-foreground">
          <p>{report.summary_en}</p>
          <p>{report.summary_zh}</p>
        </CardContent>
      </Card>
      <div className="grid gap-4 md:grid-cols-2">
        <Card className="rounded-lg">
          <CardHeader>
            <CardTitle>Dimension scores</CardTitle>
            <CardDescription>Pronunciation, fluency, grammar, vocabulary, and interaction.</CardDescription>
          </CardHeader>
          <CardContent className="flex flex-col gap-4">
            {Object.entries(report.dimension_scores).map(([key, value]) => (
              <Progress key={key} value={Math.min(100, value)}>
                <ProgressLabel className="capitalize">{key}</ProgressLabel>
                <span className="ml-auto text-sm text-muted-foreground tabular-nums">{value}</span>
              </Progress>
            ))}
          </CardContent>
        </Card>
        <Card className="rounded-lg">
          <CardHeader>
            <CardTitle>Recommended phrases</CardTitle>
            <CardDescription>Use these in the next scenario.</CardDescription>
          </CardHeader>
          <CardContent>
            <ul className="flex flex-col gap-2 text-sm">
              {report.recommended_phrases.map((phrase) => (
                <li key={phrase} className="rounded-lg border bg-accent/20 p-3">
                  {phrase}
                </li>
              ))}
            </ul>
          </CardContent>
        </Card>
      </div>
      <Card className="rounded-lg">
        <CardHeader>
          <CardTitle>Transcript</CardTitle>
          <CardDescription>Captured turns from this practice session.</CardDescription>
        </CardHeader>
        <CardContent>
          <ScrollArea className="max-h-72">
          <div className="flex flex-col gap-2 pr-3">
          {turns.map((turn) => (
            <p key={turn.id} className="rounded-lg bg-muted p-3 text-sm">
              <Badge variant="outline" className="mr-2">
                {turn.speaker}
              </Badge>
              {turn.text}
            </p>
          ))}
          {!turns.length ? <p className="text-sm text-muted-foreground">No transcript turns captured yet.</p> : null}
          </div>
          </ScrollArea>
        </CardContent>
      </Card>
      <Card className="rounded-lg">
        <CardHeader>
          <CardTitle>Recordings</CardTitle>
          <CardDescription>Audio assets saved for review.</CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col gap-3">
          {audioAssets.map((asset) => {
            const src = mediaUrl(asset.signed_url);
            return (
              <div key={asset.id} className="rounded-lg border p-3">
                <p className="flex items-center gap-2 text-sm text-muted-foreground">
                  <Volume2 />
                  {asset.mime_type} · {asset.duration_sec ? `${asset.duration_sec.toFixed(1)}s` : "duration pending"} · {asset.storage_provider}
                </p>
                {src ? <audio className="mt-2 w-full" controls src={src} /> : null}
              </div>
            );
          })}
          {!audioAssets.length ? <p className="text-sm text-muted-foreground">No recordings saved for this session yet.</p> : null}
        </CardContent>
      </Card>
    </div>
  );
}
