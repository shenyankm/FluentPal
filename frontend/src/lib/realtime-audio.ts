// Realtime audio helpers for the practice room.
//
// These utilities cover the browser-to-backend capture path (Float32 -> PCM16
// base64) and a stable playback queue that schedules incoming AI audio deltas
// back-to-back on a single AudioContext timeline. Keeping this logic outside the
// React component makes it unit-testable without a DOM.

/** Convert a Float32 mono frame to a base64-encoded little-endian PCM16 string. */
export function floatTo16BitPcmBase64(input: Float32Array): string {
  const buffer = new ArrayBuffer(input.length * 2);
  const view = new DataView(buffer);
  for (let index = 0; index < input.length; index += 1) {
    const sample = Math.max(-1, Math.min(1, input[index] ?? 0));
    view.setInt16(index * 2, sample < 0 ? sample * 0x8000 : sample * 0x7fff, true);
  }
  const bytes = new Uint8Array(buffer);
  let binary = "";
  for (let index = 0; index < bytes.byteLength; index += 1) {
    binary += String.fromCharCode(bytes[index] ?? 0);
  }
  return btoa(binary);
}

/** Decode a base64 PCM16 chunk into a normalized Float32Array. */
export function pcm16Base64ToFloat32(base64: string): Float32Array {
  const binary = atob(base64);
  const length = Math.floor(binary.length / 2);
  const output = new Float32Array(length);
  const view = new DataView(new ArrayBuffer(binary.length));
  for (let index = 0; index < binary.length; index += 1) {
    view.setUint8(index, binary.charCodeAt(index) & 0xff);
  }
  for (let index = 0; index < length; index += 1) {
    output[index] = view.getInt16(index * 2, true) / 0x8000;
  }
  return output;
}

interface AudioContextLike {
  readonly currentTime: number;
  readonly destination: AudioNode;
  readonly sampleRate: number;
  createBuffer(channels: number, length: number, sampleRate: number): AudioBuffer;
  createBufferSource(): AudioBufferSourceNode;
}

/**
 * Schedules AI audio deltas as gap-free playback on a single AudioContext.
 *
 * Each enqueued PCM16 chunk is converted to an AudioBuffer and started exactly
 * when the previous chunk ends, so streamed deltas play as one continuous voice.
 * ``flush`` stops everything immediately, which the practice room uses for
 * barge-in interruptions.
 */
export class AudioPlaybackQueue {
  private readonly context: AudioContextLike;
  private readonly inputSampleRate: number;
  private nextStartTime = 0;
  private readonly active = new Set<AudioBufferSourceNode>();

  constructor(context: AudioContextLike, inputSampleRate = 24000) {
    this.context = context;
    this.inputSampleRate = inputSampleRate;
  }

  /** Number of buffers currently scheduled or playing. */
  get pending(): number {
    return this.active.size;
  }

  enqueue(base64: string): void {
    const samples = pcm16Base64ToFloat32(base64);
    if (samples.length === 0) {
      return;
    }
    const buffer = this.context.createBuffer(1, samples.length, this.inputSampleRate);
    buffer.getChannelData(0).set(samples);
    const source = this.context.createBufferSource();
    source.buffer = buffer;
    source.connect(this.context.destination);
    const startAt = Math.max(this.context.currentTime, this.nextStartTime);
    source.onended = () => {
      this.active.delete(source);
    };
    this.active.add(source);
    source.start(startAt);
    this.nextStartTime = startAt + buffer.duration;
  }

  /** Stop all scheduled audio immediately (used for barge-in). */
  flush(): void {
    for (const source of this.active) {
      try {
        source.stop();
      } catch {
        // A source that never started yet throws; ignore it.
      }
    }
    this.active.clear();
    this.nextStartTime = this.context.currentTime;
  }
}
