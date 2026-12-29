// Target-XS - live preview: one app on one board, as WebAssembly in the browser
// Version: P1V1R15 | Magic: TGXS-P1V1R15-20261228 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// The app is C code with an endless loop, as on the board. Where it waits, it yields: tools/preview/host.c calls frame(),
// the browser stops the C code there (JavaScript Promise Integration), draws, takes the finger, and lets it go on in the
// next frame. No thread, no server, nothing is sent anywhere.
"use strict";

class Tgxs {
  static able() { return typeof WebAssembly === "object" && "Suspending" in WebAssembly && "promising" in WebAssembly; }

  // on: {text(line), state({backlight, led}), end(message)}
  constructor(bytes, canvas, on) {
    Object.assign(this, { bytes, canvas, on, running: false, drawn: -1, line: "", quiet: true });
  }

  async start() {
    const module = await WebAssembly.compile(this.bytes);
    const tgxs = {
      frame: new WebAssembly.Suspending((now) => this.frame(now)),
      to_worker: new WebAssembly.Suspending((stack) => this.toWorker(stack)),
      to_app: new WebAssembly.Suspending(() => this.toApp()),
      epoch: () => this.epoch,
      beep: (at, ms) => this.beep(at, ms),
    };
    const wasi = { fd_write: (fd, iov, n, out) => this.write(fd, iov, n, out), proc_exit: (code) => { throw new Error("the app ended (code " + code + ")"); },
                   args_sizes_get: (a, b) => { this.u32()[a >> 2] = 0; this.u32()[b >> 2] = 0; return 0; }, args_get: () => 0, fd_close: () => 0,
                   fd_fdstat_get: (fd, p) => { new Uint8Array(this.x.memory.buffer).fill(0, p, p + 24); new Uint8Array(this.x.memory.buffer)[p] = 2; return 0; } };
    const imports = { tgxs, wasi_snapshot_preview1: {} };
    for (const i of WebAssembly.Module.imports(module))
      if (i.module === "wasi_snapshot_preview1") imports.wasi_snapshot_preview1[i.name] = wasi[i.name] || (() => 52);      // 52: not there
    this.x = (await WebAssembly.instantiate(module, imports)).exports;
    this.epoch = Math.floor(Date.now() / 1000);
    const zone = new TextEncoder().encode((Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC").slice(0, 47) + "\0");
    new Uint8Array(this.x.memory.buffer).set(zone, this.x.tgxs_zone());
    const s = this.x.tgxs_state() >> 2;
    [this.w, this.h] = this.u32().subarray(s, s + 2);
    this.stateAt = s;
    this.canvas.width = this.w;
    this.canvas.height = this.h;
    this.pen = this.canvas.getContext("2d");
    this.running = true;
    this.last = performance.now();
    WebAssembly.promising(this.x._start)().then(() => this.end("the app ended"), (e) => this.end(e && e.message || String(e)));
  }

  stop() { this.running = false; }
  end(message) { const mine = this.running; this.running = false; if (mine && this.on.end) this.on.end(message); }
  u32() { return new Uint32Array(this.x.memory.buffer); }
  finger(x, y, down) { if (this.running) this.x.tgxs_finger(x, y, down ? 1 : 0); }

  // the app waits: show what it has drawn, then let it go on for as long as has passed. The C code's stack pointer is one
  // global for app and worker, so each keeps its own over the wait.
  async frame(now) {
    const sp = this.x.__stack_pointer.value;
    this.show();
    await new Promise((go) => requestAnimationFrame(go));
    if (!this.running) throw new Error("stopped");
    const t = performance.now(), passed = Math.min(100, Math.max(1, t - this.last));      // after a pause the app does not run after it
    this.last = t;
    this.x.__stack_pointer.value = sp;
    return now + passed;
  }

  async toWorker(stack) {
    const sp = this.x.__stack_pointer.value, back = new Promise((go) => { this.app = go; });
    if (this.worker) this.worker();
    else {
      this.x.__stack_pointer.value = stack;
      WebAssembly.promising(this.x.tgxs_work)().catch((e) => { this.end("worker: " + (e && e.message || e)); this.app(); });
    }
    await back;
    if (!this.running) throw new Error("stopped");
    this.x.__stack_pointer.value = sp;
  }

  async toApp() {
    const sp = this.x.__stack_pointer.value, back = new Promise((go) => { this.worker = go; });
    this.app();
    await back;
    if (!this.running) throw new Error("stopped");
    this.x.__stack_pointer.value = sp;
  }

  show() {
    const [backlight, led, drawn] = this.u32().subarray(this.stateAt + 2, this.stateAt + 5);
    if (drawn !== this.drawn) {
      this.drawn = drawn;
      const at = this.x.tgxs_picture();
      this.pen.putImageData(new ImageData(new Uint8ClampedArray(this.x.memory.buffer.slice(at, at + this.w * this.h * 4)), this.w, this.h), 0, 0);
    }
    if (backlight !== this.backlight || led !== this.led) {
      this.backlight = backlight;
      this.led = led;
      this.canvas.style.filter = backlight >= 100 ? "" : "brightness(" + backlight / 100 + ")";
      if (this.on.state) this.on.state({ backlight, led });
    }
  }

  write(fd, iov, n, out) {
    const m = this.u32(), b = new Uint8Array(this.x.memory.buffer);
    let sum = 0;
    for (let i = 0; i < n; i++) {
      const at = m[(iov >> 2) + 2 * i], len = m[(iov >> 2) + 2 * i + 1];
      this.line += new TextDecoder().decode(b.slice(at, at + len));
      sum += len;
    }
    const lines = this.line.split("\n");
    this.line = lines.pop();
    for (const l of lines) if (this.on.text) this.on.text(l);
    m[out >> 2] = sum;
    return 0;
  }

  beep(at, ms) {
    if (this.quiet || !this.audio) return;
    const o = this.audio.createOscillator(), g = this.audio.createGain(), t = this.audio.currentTime + at / 1000;
    o.type = "square";
    o.frequency.value = 2700;
    g.gain.value = 0.03;
    o.connect(g).connect(this.audio.destination);
    o.start(t);
    o.stop(t + ms / 1000);
  }
}
