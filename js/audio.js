(function (global) {
  const AudioFX = {
    ctx: null,
    muted: false,
    ensure() {
      if (!this.ctx) {
        const Ctx = window.AudioContext || window.webkitAudioContext;
        if (Ctx) this.ctx = new Ctx();
      }
      if (this.ctx && this.ctx.state === "suspended") this.ctx.resume();
    },
    toggle() {
      this.muted = !this.muted;
      return this.muted;
    },
    tone(freq, dur, type, gain, slide) {
      if (this.muted) return;
      this.ensure();
      if (!this.ctx) return;
      const t = this.ctx.currentTime;
      const osc = this.ctx.createOscillator();
      const g = this.ctx.createGain();
      osc.type = type || "square";
      osc.frequency.setValueAtTime(freq, t);
      if (slide) osc.frequency.exponentialRampToValueAtTime(Math.max(40, slide), t + dur);
      g.gain.setValueAtTime(gain || 0.05, t);
      g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
      osc.connect(g);
      g.connect(this.ctx.destination);
      osc.start(t);
      osc.stop(t + dur + 0.02);
    },
    noise(dur, gain) {
      if (this.muted) return;
      this.ensure();
      if (!this.ctx) return;
      const n = Math.floor(this.ctx.sampleRate * dur);
      const buf = this.ctx.createBuffer(1, n, this.ctx.sampleRate);
      const data = buf.getChannelData(0);
      for (let i = 0; i < n; i++) data[i] = (Math.random() * 2 - 1) * (1 - i / n);
      const src = this.ctx.createBufferSource();
      const g = this.ctx.createGain();
      src.buffer = buf;
      g.gain.value = gain || 0.04;
      src.connect(g);
      g.connect(this.ctx.destination);
      src.start();
    },
    place() { this.tone(420, 0.08, "triangle", 0.05); this.tone(640, 0.1, "sine", 0.04); },
    shoot() { this.tone(520, 0.05, "square", 0.025, 240); },
    magic() { this.tone(720, 0.09, "sine", 0.04, 1180); },
    hit() { this.tone(180, 0.05, "sawtooth", 0.03, 90); },
    kill() { this.noise(0.12, 0.05); this.tone(240, 0.12, "triangle", 0.04, 80); },
    gold() { this.tone(880, 0.07, "sine", 0.04); this.tone(1320, 0.09, "sine", 0.03); },
    wave() { this.tone(196, 0.18, "sawtooth", 0.05); this.tone(294, 0.22, "triangle", 0.04); },
    ability() { this.tone(330, 0.12, "square", 0.04, 660); this.noise(0.08, 0.03); },
    upgrade() { this.tone(500, 0.08, "triangle", 0.04); this.tone(750, 0.12, "triangle", 0.04); },
    leak() { this.tone(140, 0.2, "sawtooth", 0.05, 70); },
    level() { this.tone(523, 0.1, "sine", 0.05); this.tone(659, 0.1, "sine", 0.05); this.tone(784, 0.16, "sine", 0.05); },
    win() { this.tone(392, 0.15, "triangle", 0.05); this.tone(523, 0.18, "triangle", 0.05); this.tone(659, 0.28, "triangle", 0.05); },
    lose() { this.tone(220, 0.25, "sawtooth", 0.05, 90); this.tone(110, 0.4, "sawtooth", 0.04, 50); },
  };
  global.AudioFX = AudioFX;
})(window);
