import { describe, expect, it, vi } from "vitest";

import {
  AudioPlaybackQueue,
  SilenceCommitDetector,
  floatTo16BitPcmBase64,
  frameRms,
  pcm16Base64ToFloat32,
} from "@/lib/realtime-audio";

describe("frameRms", () => {
  it("is zero for silence and positive for signal", () => {
    expect(frameRms(new Float32Array([0, 0, 0]))).toBe(0);
    expect(frameRms(new Float32Array(0))).toBe(0);
    expect(frameRms(new Float32Array([0.5, -0.5]))).toBeCloseTo(0.5, 5);
  });
});

describe("SilenceCommitDetector", () => {
  const loud = 0.2;
  const quiet = 0.0;

  it("commits after silenceMs of quiet following speech", () => {
    // frameMs=100, silenceMs=800 => commit on the 8th consecutive quiet frame.
    const detector = new SilenceCommitDetector({
      frameMs: 100,
      silenceMs: 800,
      speechThreshold: 0.01,
    });
    expect(detector.observe(loud)).toBe(false);
    let committed = false;
    for (let i = 0; i < 7; i += 1) {
      expect(detector.observe(quiet)).toBe(false);
    }
    committed = detector.observe(quiet);
    expect(committed).toBe(true);
  });

  it("ignores silence before any speech", () => {
    const detector = new SilenceCommitDetector({ frameMs: 100, silenceMs: 200 });
    for (let i = 0; i < 10; i += 1) {
      expect(detector.observe(quiet)).toBe(false);
    }
    expect(detector.hasSpeech).toBe(false);
  });

  it("resets the quiet run when speech resumes", () => {
    const detector = new SilenceCommitDetector({ frameMs: 100, silenceMs: 300 });
    detector.observe(loud);
    expect(detector.observe(quiet)).toBe(false);
    expect(detector.observe(quiet)).toBe(false);
    // Speech resumes before the 300ms boundary; the quiet run restarts.
    expect(detector.observe(loud)).toBe(false);
    expect(detector.observe(quiet)).toBe(false);
    expect(detector.observe(quiet)).toBe(false);
    expect(detector.observe(quiet)).toBe(true);
  });

  it("tracks a fresh utterance after a commit", () => {
    const detector = new SilenceCommitDetector({ frameMs: 100, silenceMs: 200 });
    detector.observe(loud);
    detector.observe(quiet);
    expect(detector.observe(quiet)).toBe(true);
    // After committing it must require speech again before the next commit.
    expect(detector.observe(quiet)).toBe(false);
    detector.observe(loud);
    detector.observe(quiet);
    expect(detector.observe(quiet)).toBe(true);
  });
});

describe("pcm conversion", () => {
  it("round-trips a float frame through base64 PCM16", () => {
    const input = new Float32Array([0, 0.5, -0.5, 1, -1]);
    const restored = pcm16Base64ToFloat32(floatTo16BitPcmBase64(input));
    expect(restored.length).toBe(input.length);
    for (let index = 0; index < input.length; index += 1) {
      expect(restored[index]).toBeCloseTo(input[index] ?? 0, 2);
    }
  });
});

class FakeBuffer {
  private readonly channel: Float32Array;
  constructor(
    public readonly length: number,
    public readonly sampleRate: number,
  ) {
    this.channel = new Float32Array(length);
  }
  get duration(): number {
    return this.length / this.sampleRate;
  }
  getChannelData(): Float32Array {
    return this.channel;
  }
}

class FakeSource {
  buffer: FakeBuffer | null = null;
  onended: (() => void) | null = null;
  startedAt: number | null = null;
  stopped = false;
  connect(): void {}
  start(when: number): void {
    this.startedAt = when;
  }
  stop(): void {
    this.stopped = true;
  }
}

class FakeContext {
  currentTime = 0;
  sampleRate = 48000;
  destination = {} as AudioNode;
  sources: FakeSource[] = [];
  createBuffer(_channels: number, length: number, sampleRate: number): FakeBuffer {
    return new FakeBuffer(length, sampleRate) as unknown as FakeBuffer;
  }
  createBufferSource(): FakeSource {
    const source = new FakeSource();
    this.sources.push(source);
    return source;
  }
}

describe("AudioPlaybackQueue", () => {
  it("schedules deltas back-to-back on the context timeline", () => {
    const context = new FakeContext();
    const queue = new AudioPlaybackQueue(context as never, 16000);
    const chunk = floatTo16BitPcmBase64(new Float32Array(1600));

    queue.enqueue(chunk);
    queue.enqueue(chunk);

    expect(context.sources).toHaveLength(2);
    const [first, second] = context.sources;
    expect(first?.startedAt).toBe(0);
    // 1600 samples at 16kHz == 0.1s, so the second buffer starts right after.
    expect(second?.startedAt).toBeCloseTo(0.1, 5);
    expect(queue.pending).toBe(2);
  });

  it("flush stops all scheduled sources for barge-in", () => {
    const context = new FakeContext();
    const queue = new AudioPlaybackQueue(context as never, 16000);
    queue.enqueue(floatTo16BitPcmBase64(new Float32Array(1600)));
    const stopSpy = vi.spyOn(context.sources[0] as FakeSource, "stop");

    queue.flush();

    expect(stopSpy).toHaveBeenCalled();
    expect(queue.pending).toBe(0);
  });

  it("ignores empty chunks", () => {
    const context = new FakeContext();
    const queue = new AudioPlaybackQueue(context as never, 16000);
    queue.enqueue(floatTo16BitPcmBase64(new Float32Array(0)));
    expect(context.sources).toHaveLength(0);
  });
});
