"use client";

import { useEffect, useRef, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import {
  Bot,
  CheckCircle2,
  MessageSquareText,
  Mic,
  Pause,
  PhoneOff,
  Radio,
  Send,
  Sparkles,
  User,
} from "lucide-react";

import { MetricCard } from "@/components/metric-card";
import { Badge } from "@/components/ui/badge";
import { BorderBeam } from "@/components/ui/border-beam";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardAction,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Field, FieldDescription, FieldGroup, FieldLabel } from "@/components/ui/field";
import { AnimatedGridPattern } from "@/components/ui/animated-grid-pattern";
import { NumberTicker } from "@/components/ui/number-ticker";
import { ScrollArea } from "@/components/ui/scroll-area";
import { ShimmerButton } from "@/components/ui/shimmer-button";
import { Textarea } from "@/components/ui/textarea";
import { useI18n, type TranslationKey } from "@/i18n";
import { endSession, mediaUrl, uploadSessionAudio, wsUrl } from "@/lib/api";
import {
  AudioPlaybackQueue,
  SilenceCommitDetector,
  floatTo16BitPcmBase64,
  frameRms,
} from "@/lib/realtime-audio";
import { cn } from "@/lib/utils";
import type { Correction, Report } from "@/types/api";

const CAPTURE_SAMPLE_RATE = 16000;
const PLAYBACK_SAMPLE_RATE = 24000;
const MAX_RECONNECT_ATTEMPTS = 5;
// Each capture frame is 100ms (frameSize = sampleRate * 0.1).
const CAPTURE_FRAME_MS = 100;
// End an utterance after ~800ms of silence following detected speech.
const SILENCE_COMMIT_MS = 800;

type Message = { speaker: "user" | "ai" | "system"; text: string; textKey?: TranslationKey };

export function PracticeRoom() {
  const params = useParams<{ sessionId: string }>();
  const router = useRouter();
  const { t } = useI18n();
  const socket = useRef<WebSocket | null>(null);
  const recorder = useRef<MediaRecorder | null>(null);
  const audioContext = useRef<AudioContext | null>(null);
  const workletNode = useRef<AudioWorkletNode | null>(null);
  const sourceNode = useRef<MediaStreamAudioSourceNode | null>(null);
  const micStream = useRef<MediaStream | null>(null);
  const playbackContext = useRef<AudioContext | null>(null);
  const playbackQueue = useRef<AudioPlaybackQueue | null>(null);
  const silenceDetector = useRef<SilenceCommitDetector | null>(null);
  const recordedChunks = useRef<BlobPart[]>([]);
  const recordStartedAt = useRef(0);
  const reconnectAttempts = useRef(0);
  const reconnectTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const intentionalClose = useRef(false);
  const [statusKey, setStatusKey] = useState<TranslationKey>("practiceRoom.status.disconnected");
  const [streaming, setStreaming] = useState(false);
  const [messages, setMessages] = useState<Message[]>([
    { speaker: "system", text: "", textKey: "practiceRoom.system.connectReady" },
  ]);
  const [corrections, setCorrections] = useState<Correction[]>([]);
  const [draft, setDraft] = useState("I want improve my English for interviews.");
  const [report, setReport] = useState<Report | null>(null);
  const [recordingUrl, setRecordingUrl] = useState<string | null>(null);

  useEffect(() => {
    return () => {
      intentionalClose.current = true;
      if (reconnectTimer.current) {
        clearTimeout(reconnectTimer.current);
      }
      socket.current?.close();
      playbackQueue.current?.flush();
      playbackContext.current?.close().catch(() => undefined);
    };
  }, []);

  function ensurePlaybackQueue(): AudioPlaybackQueue | null {
    if (typeof AudioContext === "undefined") {
      return null;
    }
    if (!playbackContext.current) {
      playbackContext.current = new AudioContext();
    }
    void playbackContext.current.resume().catch(() => undefined);
    if (!playbackQueue.current) {
      playbackQueue.current = new AudioPlaybackQueue(playbackContext.current, PLAYBACK_SAMPLE_RATE);
    }
    return playbackQueue.current;
  }

  function handleMessage(event: MessageEvent) {
    const data = JSON.parse(event.data) as { type: string; payload: Record<string, unknown> };
    if (data.type === "session.ready") {
      const resumed = Boolean(data.payload.resumed);
      setStatusKey(resumed ? "practiceRoom.status.resumed" : "practiceRoom.status.connected");
      setMessages((current) => [
        ...current,
        {
          speaker: "system",
          text: "",
          textKey: resumed
            ? "practiceRoom.system.sessionResumed"
            : "practiceRoom.system.realtimeReady",
        },
      ]);
    }
    if (data.type === "input.transcript.delta") {
      setMessages((current) => [
        ...current,
        { speaker: "user", text: String(data.payload.text ?? "") },
      ]);
    }
    if (data.type === "ai.text.delta") {
      setMessages((current) => [
        ...current,
        { speaker: "ai", text: String(data.payload.text ?? "") },
      ]);
    }
    if (data.type === "ai.audio.delta") {
      const audio = String(data.payload.audio ?? "");
      if (audio) {
        ensurePlaybackQueue()?.enqueue(audio);
      }
    }
    if (data.type === "ai.interrupted") {
      playbackQueue.current?.flush();
    }
    if (data.type === "correction.card") {
      setCorrections((current) => [data.payload as unknown as Correction, ...current]);
    }
    if (data.type === "session.ended") {
      intentionalClose.current = true;
      setReport(data.payload as unknown as Report);
    }
  }

  function openSocket() {
    // Authentication rides on the HttpOnly session cookie sent with the handshake;
    // no browser-readable token is placed in the URL.
    const ws = new WebSocket(wsUrl(`/ws/practice/${params.sessionId}`));
    socket.current = ws;
    ws.onopen = () => {
      reconnectAttempts.current = 0;
    };
    ws.onerror = () => setStatusKey("practiceRoom.status.fallbackReady");
    ws.onmessage = handleMessage;
    ws.onclose = () => {
      if (intentionalClose.current) {
        setStatusKey("practiceRoom.status.closed");
        return;
      }
      if (reconnectAttempts.current >= MAX_RECONNECT_ATTEMPTS) {
        setStatusKey("practiceRoom.status.closed");
        return;
      }
      reconnectAttempts.current += 1;
      setStatusKey("practiceRoom.status.reconnecting");
      setMessages((current) => [
        ...current,
        { speaker: "system", text: "", textKey: "practiceRoom.system.reconnecting" },
      ]);
      const delay = Math.min(4000, 500 * 2 ** (reconnectAttempts.current - 1));
      reconnectTimer.current = setTimeout(() => openSocket(), delay);
    };
  }

  function connect() {
    if (params.sessionId === "demo-session") {
      setStatusKey("practiceRoom.status.demoMode");
      return;
    }
    intentionalClose.current = false;
    reconnectAttempts.current = 0;
    openSocket();
  }

  async function saveRecording(blob: Blob) {
    if (params.sessionId === "demo-session") {
      setRecordingUrl(URL.createObjectURL(blob));
      return;
    }
    try {
      const durationSec = Math.max(1, (Date.now() - recordStartedAt.current) / 1000);
      const asset = await uploadSessionAudio(params.sessionId, blob, durationSec);
      setRecordingUrl(mediaUrl(asset.signed_url));
      setStatusKey("practiceRoom.status.recordingSaved");
    } catch {
      setRecordingUrl(URL.createObjectURL(blob));
      setStatusKey("practiceRoom.status.recordingKeptLocally");
    }
  }

  // Send one audio.commit so the relay materializes the buffered utterance into
  // a single turn. Used on a detected silence boundary and when the mic stops.
  function commitUtterance() {
    if (socket.current?.readyState === WebSocket.OPEN) {
      socket.current.send(JSON.stringify({ type: "audio.commit", payload: { text: draft } }));
    }
  }

  function stopStreaming() {
    // Flush any speech captured before the mic was turned off.
    if (silenceDetector.current?.hasSpeech) {
      commitUtterance();
    }
    silenceDetector.current = null;
    if (recorder.current?.state === "recording") {
      recorder.current.stop();
    }
    workletNode.current?.port.close();
    workletNode.current?.disconnect();
    sourceNode.current?.disconnect();
    audioContext.current?.close().catch(() => undefined);
    micStream.current?.getTracks().forEach((track) => track.stop());
    workletNode.current = null;
    sourceNode.current = null;
    audioContext.current = null;
    micStream.current = null;
    recorder.current = null;
    setStreaming(false);
    setStatusKey("practiceRoom.status.micStopped");
  }

  async function requestMic() {
    if (streaming) {
      stopStreaming();
      return;
    }
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    micStream.current = stream;
    recordedChunks.current = [];
    recordStartedAt.current = Date.now();
    if (typeof MediaRecorder !== "undefined") {
      const mediaRecorder = new MediaRecorder(stream);
      mediaRecorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          recordedChunks.current.push(event.data);
        }
      };
      mediaRecorder.onstop = () => {
        const blob = new Blob(recordedChunks.current, {
          type: mediaRecorder.mimeType || "audio/webm",
        });
        if (blob.size > 0) {
          void saveRecording(blob);
        }
      };
      mediaRecorder.start(1000);
      recorder.current = mediaRecorder;
    }
    const context = new AudioContext({ sampleRate: CAPTURE_SAMPLE_RATE });
    await context.audioWorklet.addModule("/worklets/pcm-capture-worklet.js");
    const source = context.createMediaStreamSource(stream);
    const node = new AudioWorkletNode(context, "pcm-capture-processor", {
      processorOptions: { frameSize: Math.round(CAPTURE_SAMPLE_RATE * 0.1) },
    });
    // Track per-frame loudness so we can commit on a natural pause in speech.
    silenceDetector.current = new SilenceCommitDetector({
      frameMs: CAPTURE_FRAME_MS,
      silenceMs: SILENCE_COMMIT_MS,
    });
    node.port.onmessage = (event) => {
      if (socket.current?.readyState !== WebSocket.OPEN) {
        return;
      }
      const frame = event.data as Float32Array;
      // Keep streaming every frame; the relay only buffers until audio.commit.
      socket.current.send(
        JSON.stringify({
          type: "audio.append",
          payload: {
            audio: floatTo16BitPcmBase64(frame),
            text: draft,
          },
        }),
      );
      // After ~800ms of silence following speech, end the utterance with one commit.
      if (silenceDetector.current?.observe(frameRms(frame))) {
        commitUtterance();
      }
    };
    source.connect(node);
    node.connect(context.destination);
    audioContext.current = context;
    sourceNode.current = source;
    workletNode.current = node;
    setStreaming(true);
    setStatusKey("practiceRoom.status.micStreaming");
  }

  function bargeIn() {
    playbackQueue.current?.flush();
    socket.current?.send(JSON.stringify({ type: "barge_in", payload: {} }));
  }

  function sendTurn() {
    if (socket.current?.readyState === WebSocket.OPEN) {
      // Buffer the draft text, then immediately commit it as one explicit turn.
      socket.current.send(JSON.stringify({ type: "audio.append", payload: { text: draft } }));
      socket.current.send(JSON.stringify({ type: "audio.commit", payload: { text: draft } }));
    } else {
      setMessages((current) => [
        ...current,
        { speaker: "user", text: draft },
        {
          speaker: "ai",
          text: "Good. Now add one specific result so your answer sounds stronger.",
        },
      ]);
      setCorrections((current) => [
        {
          id: crypto.randomUUID(),
          session_id: params.sessionId,
          turn_id: null,
          error_type: "expression",
          severity: 2,
          original: draft,
          corrected: draft.replace("want improve", "want to improve"),
          better_expression: "I am working on improving my spoken English.",
          explanation_zh: "want 后面通常接 to do；working on 更自然。",
          practice_sentence: "I am working on improving my spoken English for interviews.",
          should_interrupt: false,
          status: "open",
        },
        ...current,
      ]);
    }
  }

  async function finish() {
    if (socket.current?.readyState === WebSocket.OPEN) {
      intentionalClose.current = true;
      socket.current.send(JSON.stringify({ type: "end", payload: {} }));
      return;
    }
    if (params.sessionId !== "demo-session") {
      const data = await endSession(params.sessionId);
      setReport(data);
      router.push(`/practice/${params.sessionId}/report`);
    } else {
      setReport({
        id: "demo-report",
        session_id: params.sessionId,
        status: "ready",
        overall_score: 78,
        cefr_estimate: "B1",
        dimension_scores: {
          pronunciation: 76,
          fluency: 74,
          grammar: 79,
          vocabulary: 80,
          interaction: 82,
        },
        summary_zh: "本次练习完成了主要表达任务，需要减少停顿并提升表达自然度。",
        summary_en: "You completed the main task and can improve natural phrasing.",
        strengths: ["Clear intent", "Good interaction"],
        weaknesses: ["Grammar slips", "Hesitation"],
        top_corrections: [],
        recommended_phrases: ["Let me give you a concrete example."],
        next_actions: ["Review corrected sentences"],
      });
    }
  }

  const turnCount = messages.filter((item) => item.speaker !== "system").length;
  const status = t(statusKey);
  const speakerLabels = {
    ai: t("practiceRoom.speaker.ai"),
    system: t("practiceRoom.speaker.system"),
    user: t("practiceRoom.speaker.user"),
  };

  return (
    <div className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_380px]">
      <section className="flex min-w-0 flex-col gap-4">
        <div className="grid gap-3 md:grid-cols-3">
          <MetricCard
            label={t("practiceRoom.metric.connection.label")}
            value={status}
            detail={t("practiceRoom.metric.connection.detail")}
            icon={Radio}
            accent="accent"
          />
          <MetricCard
            label={t("practiceRoom.metric.turns.label")}
            value={String(turnCount)}
            detail={t("practiceRoom.metric.turns.detail")}
            icon={MessageSquareText}
            animated
          />
          <MetricCard
            label={t("practiceRoom.metric.corrections.label")}
            value={String(corrections.length)}
            detail={t("practiceRoom.metric.corrections.detail")}
            icon={CheckCircle2}
            accent="correction"
            animated
          />
        </div>
        <Card className="relative min-h-[520px] rounded-lg">
          <AnimatedGridPattern
            className="text-primary/15 [mask-image:linear-gradient(to_bottom,white,transparent)]"
            width={32}
            height={32}
            numSquares={28}
            maxOpacity={0.28}
          />
          <BorderBeam size={180} duration={12} colorFrom="#22d3ee" colorTo="#0f766e" />
          <CardHeader className="relative">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <CardTitle>{t("practiceRoom.interview.title")}</CardTitle>
                <CardDescription>{t("practiceRoom.interview.description")}</CardDescription>
              </div>
              <div className="flex items-center gap-2">
                <Badge variant={streaming ? "default" : "secondary"}>{status}</Badge>
                <Badge variant="outline">
                  {t("practiceRoom.turnsCount", { count: turnCount })}
                </Badge>
              </div>
            </div>
          </CardHeader>
          <CardContent className="relative">
            <ScrollArea className="h-[360px] pr-3">
              <div className="flex flex-col gap-3">
                {messages.map((message, index) => {
                  const isAi = message.speaker === "ai";
                  const isUser = message.speaker === "user";
                  const Icon = isAi ? Bot : isUser ? User : Sparkles;
                  return (
                    <div
                      key={`${message.speaker}-${index}`}
                      className={cn(
                        "flex gap-3 rounded-lg border p-3 text-sm",
                        isAi && "border-primary/15 bg-primary/10",
                        isUser && "ml-auto max-w-[86%] border-accent/30 bg-accent/25",
                        !isAi && !isUser && "border-border bg-muted text-muted-foreground",
                      )}
                    >
                      <span
                        className={cn(
                          "grid size-8 shrink-0 place-items-center rounded-full",
                          isAi
                            ? "bg-primary text-primary-foreground"
                            : isUser
                              ? "bg-accent text-accent-foreground"
                              : "bg-muted-foreground/10",
                        )}
                      >
                        <Icon />
                      </span>
                      <div className="min-w-0">
                        <p className="text-xs font-medium uppercase text-muted-foreground">
                          {speakerLabels[message.speaker]}
                        </p>
                        <p className="mt-1 leading-6">
                          {message.textKey ? t(message.textKey) : message.text}
                        </p>
                      </div>
                    </div>
                  );
                })}
              </div>
            </ScrollArea>
          </CardContent>
          <CardFooter className="relative flex flex-wrap gap-2 bg-card/88">
            <ShimmerButton
              onClick={connect}
              className="h-9 px-4 py-0 text-sm"
              background="linear-gradient(135deg, #0f766e 0%, #102033 100%)"
              shimmerColor="#67e8f9"
            >
              <Radio className="mr-2" />
              {t("practiceRoom.actions.connect")}
            </ShimmerButton>
            <Button
              onClick={() => void requestMic()}
              variant={streaming ? "destructive" : "secondary"}
            >
              <Mic data-icon="inline-start" />
              {streaming ? t("practiceRoom.actions.stopMic") : t("practiceRoom.actions.streamMic")}
            </Button>
            <Button onClick={bargeIn} variant="outline">
              <Pause data-icon="inline-start" />
              {t("practiceRoom.actions.bargeIn")}
            </Button>
            <Button onClick={() => void finish()} variant="destructive">
              <PhoneOff data-icon="inline-start" />
              {t("practiceRoom.actions.end")}
            </Button>
          </CardFooter>
        </Card>
        <Card className="rounded-lg">
          <CardHeader>
            <CardTitle>{t("practiceRoom.turn.title")}</CardTitle>
            <CardDescription>{t("practiceRoom.turn.description")}</CardDescription>
          </CardHeader>
          <CardContent>
            <FieldGroup>
              <Field>
                <FieldLabel htmlFor="practice-turn">{t("practiceRoom.turn.label")}</FieldLabel>
                <FieldDescription>{t("practiceRoom.turn.helper")}</FieldDescription>
                <Textarea
                  id="practice-turn"
                  value={draft}
                  onChange={(event) => setDraft(event.target.value)}
                  className="min-h-28"
                />
              </Field>
              <Button onClick={sendTurn}>
                <Send data-icon="inline-start" />
                {t("practiceRoom.turn.send")}
              </Button>
            </FieldGroup>
            {recordingUrl ? (
              <div className="mt-4 rounded-lg border p-3">
                <p className="text-sm font-medium">{t("practiceRoom.latestRecording")}</p>
                <audio className="mt-2 w-full" controls src={recordingUrl} />
              </div>
            ) : null}
          </CardContent>
        </Card>
      </section>
      <aside className="flex min-w-0 flex-col gap-4">
        <Card className="rounded-lg">
          <CardHeader>
            <CardTitle>{t("practiceRoom.corrections.title")}</CardTitle>
            <CardDescription>{t("practiceRoom.corrections.description")}</CardDescription>
            <CardAction>
              <Badge variant="secondary">{corrections.length}</Badge>
            </CardAction>
          </CardHeader>
          <CardContent>
            <ScrollArea className="max-h-[560px] pr-3">
              <div className="flex flex-col gap-3">
                {corrections.map((item) => (
                  <div key={item.id} className="rounded-lg border bg-card p-3 text-sm">
                    <div className="flex items-center justify-between gap-2">
                      <Badge variant="destructive">{item.error_type}</Badge>
                      <span className="text-xs text-muted-foreground">
                        {t("practiceRoom.corrections.severity", { severity: item.severity })}
                      </span>
                    </div>
                    <p className="mt-3 text-muted-foreground">{item.original}</p>
                    <p className="mt-1 font-medium text-primary">{item.corrected}</p>
                    <p className="mt-3 leading-6">{item.explanation_zh}</p>
                  </div>
                ))}
                {!corrections.length ? (
                  <p className="text-sm text-muted-foreground">
                    {t("practiceRoom.corrections.empty")}
                  </p>
                ) : null}
              </div>
            </ScrollArea>
          </CardContent>
        </Card>
        {report ? (
          <Card className="relative rounded-lg bg-sidebar text-sidebar-foreground">
            <BorderBeam size={160} duration={9} colorFrom="#22d3ee" colorTo="#f97316" />
            <CardHeader>
              <CardTitle>
                {report.status === "pending"
                  ? t("report.pending.title")
                  : t("practiceRoom.reportReady")}
              </CardTitle>
              <CardDescription className="text-sidebar-foreground/70">
                {report.status === "pending"
                  ? t("report.pending.description")
                  : `${report.cefr_estimate} · ${report.summary_en}`}
              </CardDescription>
            </CardHeader>
            <CardContent>
              {report.status === "pending" ? (
                <p className="text-sm text-sidebar-foreground/70">{t("report.loading")}</p>
              ) : (
                <p className="text-5xl font-semibold text-cyan-200">
                  <NumberTicker value={report.overall_score} />
                </p>
              )}
            </CardContent>
          </Card>
        ) : null}
      </aside>
    </div>
  );
}
