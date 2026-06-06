// PCM capture AudioWorklet processor for FluentPal realtime practice.
//
// Runs on the audio rendering thread, accumulates mono samples into fixed-size
// frames, and posts each frame to the main thread as a Float32Array. The main
// thread converts frames to base64 PCM16 and streams them over the WebSocket
// relay. Using an AudioWorklet replaces the deprecated ScriptProcessorNode and
// gives a stable, low-latency continuous capture path.

class PcmCaptureProcessor extends AudioWorkletProcessor {
  constructor(options) {
    super();
    const frameSize = options && options.processorOptions && options.processorOptions.frameSize;
    this.frameSize = typeof frameSize === "number" && frameSize > 0 ? frameSize : 1600;
    this.buffer = new Float32Array(this.frameSize);
    this.offset = 0;
  }

  process(inputs) {
    const input = inputs[0];
    if (!input || input.length === 0) {
      return true;
    }
    const channel = input[0];
    if (!channel) {
      return true;
    }
    for (let index = 0; index < channel.length; index += 1) {
      this.buffer[this.offset] = channel[index];
      this.offset += 1;
      if (this.offset >= this.frameSize) {
        this.port.postMessage(this.buffer.slice(0, this.frameSize));
        this.offset = 0;
      }
    }
    return true;
  }
}

registerProcessor("pcm-capture-processor", PcmCaptureProcessor);
