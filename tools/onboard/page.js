// Target-XS - the onboarding page: what a person sees decides what the display is
// Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// First the board runs a program in its RAM (boards/esp32/look): nothing is written, and a reset ends it. Only when its display is
// settled, its factory firmware is kept and a person has chosen an app, is that app written. The MAC address names the backup, which
// stays with the person: it never leaves the browser. The only requests are for the images, beside this page.
const $ = id => document.getElementById(id), sleep = ms => new Promise(r => setTimeout(r, ms));
let lang = (new URLSearchParams(location.search).get("lang") || navigator.language || "en").startsWith("de") ? "de" : "en";
const t = (k, ...a) => (DATA.text[k][lang]).replace(/\{(\d)\}/g, (_, i) => a[i]);

// ---- the line to the board -------------------------------------------------------------------------------------
class Lost extends Error {}
class Board {
  constructor(port) { this.port = port; this.n = 0; }
  async load(tell, apart = false) {                       // the program into the RAM, by the boot loader in the chip's ROM. apart: the flash is not even asked who it is
    this.line = new TOOL.Transport(this.port, false);
    this.line.trace = () => {};
    this.tool = new TOOL.ESPLoader({ transport: this.line, baudrate: 115200, romBaudrate: 115200, terminal: { clean() {}, writeLine() {}, write() {} } });
    await this.tool.detectChip("default_reset");
    this.chip = this.tool.chip.CHIP_NAME;
    if (this.chip !== "ESP32") return false;
    const img = Uint8Array.from(atob(DATA.look), c => c.charCodeAt(0)), v = new DataView(img.buffer), mark = DATA.mark;
    let at = -1;
    for (let i = 0; i < img.length - 16 && at < 0; i++) if ([...mark].every((c, k) => img[i + k] === c.charCodeAt(0))) at = i;
    let id = 0;
    if (!apart) try { await this.tool.flashSpiAttach(0); id = await this.tool.readFlashId(); } catch (e) { id = 0; }
    const size = id >> 16 & 255;
    this.flash = size >= 16 && size <= 27 ? { "flash.id": [id & 255, id >> 8 & 255, size].map(x => x.toString(16).padStart(2, "0")).join("").toUpperCase(), "flash.kb": String(2 ** size / 1024) } : {};
    let baud = 115200;
    const pkt = new Uint8Array(8);
    new DataView(pkt.buffer).setUint32(0, DATA.baud, true);
    if (DATA.baud > baud) try {                           // faster, where the line can do it
      await this.tool.command(0x0F, pkt);
      await sleep(50);
      await this.line.changeBaudrate(DATA.baud);
      await sleep(50);
      this.line.flushInput();
      if (await this.tool.isResponsive(3)) baud = DATA.baud;
    } catch (e) { /* below */ }
    if (baud < DATA.baud) {
      await this.line.disconnect();
      await this.tool.connect("default_reset", 7, false);
    }
    v.setUint32(at + 12, baud, true);
    // an ESP image: 24 bytes of header, then segments (address, length, bytes)
    const parts = [];
    let p = 24, sent = 0;
    for (let i = 0; i < img[1]; i++) { const a = v.getUint32(p, true), n = v.getUint32(p + 4, true); parts.push([a, img.slice(p + 8, p + 8 + n)]); p += 8 + n; }
    const all = parts.reduce((s, x) => s + x[1].length, 0), B = 0x1800;
    for (const [a, d] of parts) {
      const n = Math.ceil(d.length / B);
      await this.tool.memBegin(d.length, n, B, a);
      for (let i = 0; i < n; i++) { const b = d.slice(i * B, (i + 1) * B); await this.tool.memBlock(b, i); tell((sent += b.length) / all); }
    }
    this.line.flushInput();
    try { await this.tool.memFinish(v.getUint32(4, true)); } catch (e) { /* it runs already and does not answer the loader any more */ }
    return true;
  }
  // everything the board has said since the last look, line by line
  lines() {
    const b = this.line.peek(), end = b.lastIndexOf(10);
    if (end < 0) return [];
    const s = new TextDecoder().decode(b.slice(0, end));
    this.line.buffer = b.slice(end + 1);
    return s.split("\n").map(x => x.trim());
  }
  async marks() {
    let m = {}, end = Date.now() + 8000;
    while (Date.now() < end) {
      for (const l of this.lines()) {
        if (l.startsWith("TGXS look: ")) m = {};
        let x;
        if ((x = /^TGXS mark (\S+) (.*)$/.exec(l))) m[x[1]] = x[2];
        if ((x = /^TGXS marks (\d+)$/.exec(l)) && +x[1] === Object.keys(m).length && m.pins) return m;
      }
      await sleep(30);
    }
    throw new Lost();
  }
  say(what) {                                             // one command after the other, whoever says it: a quick finger clicks before the last answer is in
    const mine = (this.last || Promise.resolve()).catch(() => {}).then(() => this.send(what));
    this.last = mine;
    return mine;
  }
  async send(what) {                                      // its answer, or an error. Damaged on the way: once more
    if (this.gone) throw new Lost();
    for (let k = 0; k < 3; k++) {
      const id = ++this.n, text = "@" + id + " " + what, w = this.port.writable.getWriter();
      try { await w.write(new TextEncoder().encode(text + " *" + crc(text) + "\n")); } finally { w.releaseLock(); }
      const end = Date.now() + 2500;
      wait: while (Date.now() < end) {
        for (const l of this.lines()) {
          const x = /^TGXS @(\d+) (ok|no) ?(.*)$/.exec(l);
          if (!x || +x[1] !== id) continue;
          if (x[2] === "ok") return x[3];
          if (x[3] === "damaged") break wait;
          throw new Error(what.split(" ")[0] + ": " + x[3]);
        }
        await sleep(10);
      }
    }
    throw new Lost();
  }
  // a picture (RGBA), a few rows at a time: each waits for the board's word, a damaged one goes again
  async picture(px, w, h, tell) {
    const rows = Math.floor(8192 / (2 * w));
    for (let y = 0; y < h; y += rows) {
      const n = Math.min(rows, h - y), b = new Uint8Array(2 * w * n + 2);
      for (let i = 0, p = 4 * w * y; i < w * n; i++, p += 4) { const v = px[p] >> 3 << 11 | px[p + 1] >> 2 << 5 | px[p + 2] >> 3; b[2 * i] = v >> 8; b[2 * i + 1] = v & 255; }
      const c = parseInt(crc(b.subarray(0, -2)), 16);
      b[b.length - 2] = c >> 8; b[b.length - 1] = c & 255;
      for (let k = 0; ; k++) {
        await this.say(`img ${y} ${n}`);
        const wr = this.port.writable.getWriter();
        try { await wr.write(b); } finally { wr.releaseLock(); }
        let said = "", end = Date.now() + 4000;
        while (!said && Date.now() < end) { for (const l of this.lines()) { const x = /^TGXS img (.*)$/.exec(l); if (x) said = x[1]; } await sleep(5); }
        if (said === "ok") break;
        if (k === 3 || this.gone) throw new Lost();
      }
      tell((y + n) / h);
    }
  }
  async close() { try { await this.line.disconnect(); } catch (e) { /* gone */ } }
  async end() {                                           // reset: the board runs its own firmware again
    try { if (this.line.baudrate) { await this.port.setSignals({ dataTerminalReady: false, requestToSend: true }); await sleep(120); await this.port.setSignals({ dataTerminalReady: false, requestToSend: false }); } } catch (e) { /* gone */ }
    try { await this.line.disconnect(); } catch (e) { /* gone */ }
  }
}
function crc(s) {
  let c = 0xFFFF;
  for (const x of typeof s === "string" ? new TextEncoder().encode(s) : s) { c ^= x << 8; for (let k = 0; k < 8; k++) c = (c & 0x8000 ? c << 1 ^ 0x1021 : c << 1) & 0xFFFF; }
  return c.toString(16).toUpperCase().padStart(4, "0");
}

// ---- the flash: by esptool-js and its helper program in the RAM -----------------------------------------------------
class Flash {
  constructor(port) { this.port = port; this.speeds = DATA.speeds.slice(); this.pace = []; }
  async open() {
    await this.close();
    this.line = new TOOL.Transport(this.port, false);
    this.line.trace = () => {};
    this.tool = new TOOL.ESPLoader({ transport: this.line, baudrate: this.speeds[0], romBaudrate: 115200, terminal: { clean() {}, writeLine() {}, write() {} } });
    // the ROM's answer to "start the helper" may get lost, as the chip leaves the ROM: wait for the helper's own first word instead
    const line = this.line, read = line.read.bind(line), tool = this.tool;
    tool.memFinish = async entry => {
      const pkt = new Uint8Array(8);
      new DataView(pkt.buffer).setUint32(4, entry, true);
      await tool.command(0x06, pkt, 0, false);
      line.read = async ms => { for (;;) { const p = await read(ms); if (String.fromCharCode(...p) === "OHAI") { line.read = read; return p; } } };
    };
    this.about = await tool.main("default_reset");
    this.chip = this.tool.chip.CHIP_NAME;
    this.mac = (await this.tool.chip.readMac(this.tool)).toUpperCase();
    this.size = await this.tool.detectFlashSize();
    this.bytes = this.tool.flashSizeBytes(this.size);
  }
  async close() { try { if (this.line) await this.line.disconnect(); } catch (e) { /* gone */ } this.line = null; }
  async sum(at, n) { return (await this.tool.flashMd5sum(at, n)).toLowerCase(); }
  // every byte, in pieces the chip checks by MD5. One that arrives damaged is read again after a fresh connection, slower
  async readAll(tell) {
    const began = Date.now();
    this.pace = [[0, this.speeds[0]]];
    const N = 0x10000, out = new Uint8Array(this.bytes).fill(255), empty = md5(new Uint8Array(N).fill(255));
    for (let at = 0; at < out.length; at += N) {
      for (let k = 1; ; k++) {
        try {
          if (await this.sum(at, N) !== empty) {
            const d = await this.tool.readFlash(at, N);
            if (md5(d) !== await this.sum(at, N)) throw new Error("damaged");
            out.set(d, at);
          }
          break;
        } catch (e) {
          if (k === 5 || !this.port.readable) throw e;
          if (this.speeds.length > 1) { this.speeds.shift(); this.pace.push([at / out.length, this.speeds[0]]); }
          const mac = this.mac;
          await this.open();
          if (this.mac !== mac) throw new Lost();
        }
      }
      const part = (at + N) / out.length, s = (Date.now() - began) / 1000;
      this.took = Math.round(s);
      tell(part, `${Math.round(part * 100)} % · ${this.speeds[0] / 1000 | 0} kBaud · ${clock(s)}`);
    }
    return out;
  }
  // an image without the data partitions the board already has at the same place: a calibration stays (as tools/factory.py does)
  async write(img, addr, tell) {
    const table = b => { const t = [], v = new DataView(b.buffer, b.byteOffset); for (let p = 0; p + 32 <= b.length && v.getUint16(p, true) === 0x50AA; p += 32) t.push([b[p + 2], b[p + 3], v.getUint32(p + 4, true), v.getUint32(p + 8, true)]); return t; };
    const theirs = table(await this.tool.readFlash(0x8000, 0xC00)).map(String), parts = [];
    let at = addr;
    for (const x of table(img.slice(0x8000 - addr, 0x8C00 - addr)).filter(x => x[0] === 1 && theirs.includes(String(x))).sort((a, b) => a[2] - b[2])) {
      if (x[2] > at) parts.push({ address: at, data: img.slice(at - addr, x[2] - addr) });
      at = x[2] + x[3];
    }
    parts.push({ address: at, data: img.slice(at - addr) });
    const all = parts.reduce((n, x) => n + x.data.length, 0), before = i => parts.slice(0, i).reduce((n, x) => n + x.data.length, 0);
    await this.tool.writeFlash({ fileArray: parts, flashMode: "keep", flashFreq: "keep", flashSize: "keep", eraseAll: false, compress: true, reportProgress: (i, n) => tell(Math.min(1, (before(i) + n) / all)) });
    return parts.length > 1;
  }
}
function md5(b) {
  const K = Array.from({ length: 64 }, (_, i) => Math.floor(Math.abs(Math.sin(i + 1)) * 2 ** 32)), R = [7, 12, 17, 22, 5, 9, 14, 20, 4, 11, 16, 23, 6, 10, 15, 21];
  const n = b.length, m = new Uint8Array((n + 8 >> 6) + 1 << 6), v = new DataView(m.buffer), h = [0x67452301, 0xefcdab89 | 0, 0x98badcfe | 0, 0x10325476], w = new Int32Array(16);
  m.set(b); m[n] = 128; v.setUint32(m.length - 8, n << 3, true); v.setUint32(m.length - 4, Math.floor(n / 2 ** 29), true);
  for (let p = 0; p < m.length; p += 64) {
    for (let i = 0; i < 16; i++) w[i] = v.getInt32(p + 4 * i, true);
    let [A, B, C, D] = h;
    for (let i = 0; i < 64; i++) {
      const q = i >> 4, f = q === 0 ? B & C | ~B & D : q === 1 ? D & B | ~D & C : q === 2 ? B ^ C ^ D : C ^ (B | ~D), g = [i, 5 * i + 1, 3 * i + 5, 7 * i][q] & 15;
      const x = A + f + K[i] + w[g] | 0, y = R[4 * q + (i & 3)];
      A = D; D = C; C = B; B = B + (x << y | x >>> 32 - y) | 0;
    }
    h[0] = h[0] + A | 0; h[1] = h[1] + B | 0; h[2] = h[2] + C | 0; h[3] = h[3] + D | 0;
  }
  v.setInt32(0, h[0], true); v.setInt32(4, h[1], true); v.setInt32(8, h[2], true); v.setInt32(12, h[3], true);
  return hex(m.slice(0, 16));
}
const clock = s => Math.floor(s / 60) + ":" + String(Math.floor(s % 60)).padStart(2, "0");
const hex = b => Array.from(b, x => x.toString(16).padStart(2, "0")).join("");
const sha256 = async b => hex(new Uint8Array(await crypto.subtle.digest("SHA-256", b)));

// a ZIP of a few files, so that a backup and what is said about it stay together
async function zip(files) {
  const enc = new TextEncoder(), T = Array.from({ length: 256 }, (_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? n >>> 1 ^ 0xEDB88320 : n >>> 1; return n >>> 0; });
  const out = [], dir = [];
  let at = 0;
  for (const [name, data] of files) {
    let c = 0xFFFFFFFF;
    for (const x of data) c = c >>> 8 ^ T[(c ^ x) & 255];
    const pack = new Uint8Array(await new Response(new Blob([data]).stream().pipeThrough(new CompressionStream("deflate-raw"))).arrayBuffer()), n = enc.encode(name);
    const head = new DataView(new ArrayBuffer(26));
    [[0, 20, 2], [2, 0, 2], [4, 8, 2], [6, 0, 2], [8, 0x5D9F, 2], [10, (c ^ 0xFFFFFFFF) >>> 0, 4], [14, pack.length, 4], [18, data.length, 4], [22, n.length, 2], [24, 0, 2]].forEach(([o, x, k]) => k === 2 ? head.setUint16(o, x, true) : head.setUint32(o, x, true));
    const h = new Uint8Array(head.buffer), tail = new Uint8Array(14);
    new DataView(tail.buffer).setUint32(10, at, true);
    out.push(new Uint8Array([80, 75, 3, 4]), h, n, pack);
    dir.push(new Uint8Array([80, 75, 1, 2, 20, 0]), h, tail, n);
    at += 30 + n.length + pack.length;
  }
  const len = dir.reduce((x, y) => x + y.length, 0), end = new DataView(new ArrayBuffer(22));
  end.setUint32(0, 0x06054B50, true); end.setUint16(8, files.length, true); end.setUint16(10, files.length, true); end.setUint32(12, len, true); end.setUint32(16, at, true);
  return new Blob([...out, ...dir, end.buffer], { type: "application/zip" });
}

// what starts in a flash: [name, version, is it an app of Target-XS?] of the app at 0x10000
function inside(b) {
  const s = (o, n) => new TextDecoder().decode(b.slice(o, o + n)).split("\0")[0], v = new DataView(b.buffer, b.byteOffset);
  if (b[0] !== 0xE9 || v.getUint32(32, true) !== 0xABCD5432) return ["", "", false];
  return [s(80, 32), s(48, 32), /^P\d+V\d+R\d+$/.test(s(48, 32))];
}

// the console of the running app: its board check, then its clock
async function hear(port, app, tell) {
  const out = { check: null, clock: false }, enc = new TextEncoder(), dec = new TextDecoder();
  await port.open({ baudRate: 115200, bufferSize: 65536 });
  const r = port.readable.getReader(), w = port.writable.getWriter();
  const zone = Intl.DateTimeFormat().resolvedOptions().timeZone, D = DATA.tz, mine = zone in D.zones ? zone : "UTC";
  let buf = "", over = false, sent = 0, asked = 0;
  const timer = setInterval(() => { if (Date.now() > stop) { over = true; r.cancel().catch(() => {}); } else if (out.check === "passed" && !sent && Date.now() - asked > 1500) { asked = Date.now(); w.write(enc.encode("\nclock?\n")).catch(() => {}); } }, 200);
  let stop = Date.now() + 25000;
  try {
    while (!over && !out.clock) {
      const { value, done } = await r.read();
      if (done) break;
      buf += dec.decode(value, { stream: true });
      for (let i; (i = buf.indexOf("\n")) >= 0;) {
        const l = buf.slice(0, i); buf = buf.slice(i + 1);
        let x;
        if (/board check passed/.test(l) && !out.check) { out.check = "passed"; stop = Date.now() + 15000; tell(); }
        if ((x = /board check failed: *(.*)/.exec(l))) { out.check = "failed"; out.why = x[1].replace("- nothing is driven", "").trim(); over = true; }
        if (/display did not start/.test(l)) { out.check = "failed"; out.why = l.trim(); over = true; }
        if (/TGXS clock: .*rtc=/.test(l) && sent < 3 && out.check === "passed") { sent++; const at = Math.floor(Date.now() / 1000) + 1; await sleep(at * 1000 - Date.now()); await w.write(enc.encode(timeLine(at, mine, "pc"))); }
        if (/TGXS settime: ok /.test(l)) { out.clock = true; out.zone = mine; }
      }
    }
  } finally {
    clearInterval(timer);
    await r.cancel().catch(() => {}); r.releaseLock(); w.releaseLock();
    await port.close().catch(() => {});
  }
  return out;
}
function timeLine(utc, zone, mode) { const D = DATA.tz, s = `settime ${utc} ${zone} ${D.rules[D.zones[zone]]} ${D.iana} ${mode}`; return `${s} *${crc(s)}\n`; }

// ---- which board? The same rule as factory probe: only the pins and the chip, nothing is asked --------------------
function judge(marks, flash) {
  const now = { ...flash }, c = /^(\S+) rev/.exec(marks.chip || "");
  if (c) now.chip = c[1];
  const pins = s => Object.fromEntries(s.split(" ").map(x => x.split(":"))), p = pins(marks.pins);
  const alike = (a, b) => a === b || (a === "l" || b === "l") && "ldo".includes(a) && "ldo".includes(b);
  return DATA.boards.map(b => {
    const apart = [];
    if (now.chip && b.marks.chip !== now.chip) apart.push("chip");
    if (now["flash.kb"] && b.marks["flash.kb"] !== now["flash.kb"]) apart.push("flash");
    for (const [k, v] of Object.entries(pins(b.marks.pins))) if (!alike(v, p[k] ?? "-")) apart.push("GPIO " + k);
    return { board: b, apart };
  }).sort((a, b) => a.apart.length - b.apart.length);
}

// ---- the pictures, as boards/esp32/look/main/panel.c draws them (tests/test_onboard.py compares them) ---------------
const RGB = { black: "#000", white: "#fff", red: "#f00", green: "#0f0", blue: "#00f" };
// what a board of an unknown type may be known by: nothing in it tells one board from another of its kind
const measured = (marks, flash, best) => ({ Chip: marks.chip, ...(flash && flash["flash.kb"] ? { Flash: flash["flash.kb"] + " KB, id " + flash["flash.id"] } : {}), Pins: marks.pins, Nearest: best.board.id + " (" + best.apart.join(", ") + ")" });
function rects(name, w, h) {
  const m = Math.min(w, h), k = Math.trunc(m / 5), u = Math.trunc(m / 12), H = x => Math.trunc(x / 2);
  const f = (x, y) => [[x, y, u + H(u), 8 * u, "white"], [x, y, 5 * u, u + H(u), "white"], [x, y + 3 * u, 4 * u, u + H(u), "white"]];
  const fx = H(w) - H(5 * u), fy = H(h) - 4 * u, back = [0, 0, w, h, "black"];
  if (name === "fields") return [[0, 0, H(w), H(h), "red"], [H(w), 0, w - H(w), H(h), "green"], [0, H(h), H(w), h - H(h), "blue"], [H(w), H(h), w - H(w), h - H(h), "white"]];
  if (name === "whole") return [back, [0, 0, k, k, "red"], [w - k, 0, k, k, "green"], [0, h - k, k, k, "blue"], ...f(fx, fy)];
  if (name === "ring") return [back, [H(w) - k, H(h) - k, 2 * k, 2 * k, "white"]];
  if (name === "red") return [back, [H(k), H(k), w - k, h - k, "red"]];
  if (name === "f") return [back, ...f(fx, fy)];
  return [back];
}
function picture(name, w, h, turn = {}) {                 // turn: how it would look on a display set up wrongly
  const c = document.createElement("canvas"), g = c.getContext("2d");
  c.width = w; c.height = h;
  if (turn.mx) { g.translate(w, 0); g.scale(-1, 1); }
  if (turn.my) { g.translate(0, h); g.scale(1, -1); }
  for (const [x, y, a, b, col] of rects(name, w, h)) { g.fillStyle = RGB[turn.swap && { red: "blue", blue: "red" }[col] || turn.invert && { black: "white", white: "black" }[col] || col]; g.fillRect(x, y, a, b); }
  c.setAttribute("role", "img");
  return c;
}

// ---- one card at a time ----------------------------------------------------------------------------------------
let redraw = () => {}, answer = null, steps = 0;
function card(title, lines = [], more = []) {
  $("card").replaceChildren(Object.assign(document.createElement("h1"), { textContent: title }),
    ...lines.map(l => l instanceof Node ? l : Object.assign(document.createElement("p"), { textContent: l })), ...more);
}
function way(done) {
  $("way").hidden = !done;
  $("way").replaceChildren(...Array.from({ length: 6 }, (_, i) => Object.assign(document.createElement("i"), { className: i < done ? "done" : "" })));
}
// ask(): the text of a question by its key, an example to look at, the answers [value, text key or canvas, main?]
function ask(key, answers, o = {}) {
  return new Promise((yes, no) => {
    answer = { no };
    const draw = () => {
      const row = Object.assign(document.createElement("div"), { className: "answers" });
      for (const [value, what, go] of answers) {
        const b = Object.assign(document.createElement("button"), { type: "button", className: go ? "go" : "" });
        b.dataset.answer = value;
        if (Array.isArray(what)) { b.className = "pic"; b.append(what[0](), Object.assign(document.createElement("span"), { textContent: t(what[1]) })); }
        else b.textContent = t(what);
        b.onclick = async () => { if (o.stay && await o.stay(value, row)) return; answer = null; yes(value); };
        row.append(b);
      }
      const show = Object.assign(document.createElement("div"), { className: "show" });
      if (o.example) show.append(o.example(), Object.assign(document.createElement("span"), { className: "dim", textContent: t("shall") }));
      const stop = Object.assign(document.createElement("button"), { type: "button", className: "link", id: "stop", textContent: t("stop") });
      stop.onclick = () => { answer = null; no(new Error("stop")); };
      card(t(key, ...(o.words || [])), DATA.text[key + "_more"] ? [t(key + "_more", ...(o.words || []))] : [], [...(o.example ? [show] : []), row, stop]);
      $("card").dataset.ask = key;
    };
    redraw = draw;
    draw();
    if (o.until) o.until().then(v => { if (v !== undefined) { answer = null; yes(v); } }, no);
  });
}

// ---- the questions ---------------------------------------------------------------------------------------------
async function look(b, B) {
  const d = B.display, s = { mode: d.mode, khz: 20000, bgr: d.bgr, mx: d.mirror_x, my: d.mirror_y, invert: d.invert }, told = {};
  const set = () => b.say(`disp ${s.mode} ${s.khz} ${(s.bgr ? 8 : 0) | (s.mx ? 0x40 : 0) | (s.my ? 0x80 : 0)} ${s.invert ? 1 : 0} ${d.w} ${d.h}`);
  const example = (name, turn) => () => picture(name, d.w, d.h, turn);
  await b.say("pins " + B.pins.join(" "));
  if (B.touch) await b.say("touch " + B.touch.join(" "));
  if (B.led) await b.say("led " + B.led.join(" "));

  way(1);
  await b.say("light 2");
  if (await ask("blink", [["yes", "yes", 1], ["no", "no"]]) === "no") return { told: { light: false }, why: "nolight" };
  told.light = true;

  way(2);
  let seen = false;
  const first = s.mode, tries = [[first, 20000], [first ? 0 : 3, 20000], [first, 8000], [first ? 0 : 3, 8000]];
  for (const [i, [mode, khz]] of tries.entries()) {
    Object.assign(s, { mode, khz });
    await set();
    await b.say("show fields");
    await b.say("light 1");
    if ((seen = await ask(i ? "now" : "see", [["yes", "yes", 1], ["no", "nothing"]], { words: [i + 1, tries.length] }) === "yes")) break;
  }
  if (!seen) return { told, why: "nopicture" };

  way(3);
  for (let round = 0; ; round++) {
    await set();
    await b.say("show whole");
    if (await ask("same", [["yes", "exactly", 1], ["no", "different"]], { example: example("whole") }) === "yes") break;
    if (round === 2) return { told, why: "nomatch" };
    await b.say("show ring");
    if (await ask("ground", [["black", [example("ring"), "g_black"]], ["white", [example("ring", { invert: 1 }), "g_white"]]]) === "white") { s.invert = !s.invert; await set(); }
    await b.say("show red");
    const c = await ask("colour", [["red", [example("red"), "red"]], ["blue", [example("red", { swap: 1 }), "blue"]], ["other", "other"]]);
    if (c === "blue") { s.bgr = !s.bgr; await set(); }
    await b.say("show f");
    const f = await ask("letter", [["00", [example("f"), "f_right"]], ["10", [example("f", { mx: 1 }), "f_mirror"]], ["01", [example("f", { my: 1 }), "f_upside"]], ["11", [example("f", { mx: 1, my: 1 }), "f_turned"]]]);
    s.mx = s.mx !== (f[0] === "1"); s.my = s.my !== (f[1] === "1");
  }
  told.picture = true;

  way(4);
  if (!d.measured || d.varies) {
    await b.say("show red");
    await b.say("flip 1");
    told.controller = await ask("still", [["other", "stays"], ["st7789", "changes"]]);
    await b.say("flip 0");
    const looks = DATA.looks[told.controller], use = async i => {
      await set();
      for (const r of looks[i].regs) { const x = /^wait (\d+)$/.exec(r); if (x) await sleep(+x[1]); else await b.say("reg " + r); }
      await b.say("show tones");
    };
    await use(0);
    let at = 0;
    told.look = looks[at].id;
    const pick = await ask("nicer", [...looks.map((x, i) => [String(i), "look_" + "abc"[i]]), ["ok", "take", 1]], {
      stay: async (v, row) => { if (v === "ok") return false; at = +v; row.querySelectorAll("button").forEach(x => x.classList.toggle("on", x.dataset.answer === v)); await use(at); return true; } });
    if (pick === "ok") told.look = looks[at].id;
  }
  if (!d.view || d.varies) {                              // no chip can tell: which way may one tilt it before the picture turns pale?
    await b.say("show tones");
    told.pale = await ask("pale", [["ends", "pale_ends"], ["sides", "pale_sides"], ["both", "pale_both"], ["none", "pale_none"]]);
  }

  way(5);
  if (B.touch) {
    let run = true;
    await b.say("show cross 500 500");
    const hit = async () => {
      let up = false, n = 0;
      while (run) {
        const [x, y, z] = (await b.say("finger")).split(" ").map(Number);
        if (z < 350) { up = true; n = 0; } else if (up && ++n === 3) return "hit " + x + " " + y;
        await sleep(40);
      }
    };
    const r = await ask("tap", [["no", "nothing_happens"]], { until: hit });
    run = false;
    await sleep(80);
    told.touch = r !== "no";
  }
  if (B.led) {
    let run = true;
    (async () => { for (let i = 0; run; i = (i + 1) % 3) { try { await b.say("lamp " + [0, 1, 2].map(k => k === i ? 1 : 0).join(" ")); } catch (e) { return; } await sleep(1200); } })();
    told.led = await ask("lamp", [["yes", "right", 1], ["colours", "wrong_colours"], ["no", "dark"]]);
    run = false;
    await b.say("lamp 0 0 0");
  }
  way(6);
  return { told, set: { spi_mode: s.mode, khz_seen: s.khz, color_order: s.bgr ? "bgr" : "rgb", invert: s.invert, mirror_x: s.mx, mirror_y: s.my } };
}

const el = (tag, o, ...kids) => { const e = Object.assign(document.createElement(tag), o); e.append(...kids); return e; };
const button = (key, on, o = {}) => el("button", { type: "button", className: "go", textContent: t(key), onclick: on, ...o });

// ---- keep what is on the board, then write an app -------------------------------------------------------------------
const fits = (set, d) => !!set && set.spi_mode === d.mode && (set.color_order === "bgr") === d.bgr && set.invert === d.invert && set.mirror_x === d.mirror_x && set.mirror_y === d.mirror_y;
const appsOf = B => DATA.apps.filter(a => a.board === B.id);
function busy(key, ...bar) { redraw = () => { card(t(key), [t(key + "_more")], bar); $("card").dataset.ask = key; }; redraw(); }
const progress = () => el("progress", { max: 1, value: 0 });

async function install(port, B) {
  const f = new Flash(port), bar = progress(), note = el("p", { className: "dim", id: "note" }), tell = (x, s = "") => { bar.value = x; note.textContent = s; };
  const gone = () => { if (answer) { const a = answer; answer = null; a.no(new Lost()); } };
  port.addEventListener("disconnect", gone);
  let written = false;
  way(1);
  try {
    busy("loading", bar);
    await f.open();
    const has = inside(await f.tool.readFlash(0x10000, 256));
    let kept = await ask(has[2] ? "ours" : "keep", has[2] ? [["skip", "go_on", 1], ["read", "read_again"]] : [["read", "read_it", 1], ["have", "have_it"]], { words: [has[0] + " " + has[1]] });
    while (kept !== "skip") {
      if (kept === "have") {
        const file = await pick();
        busy("comparing", bar); tell(0);
        const b = file ? new Uint8Array(await file.arrayBuffer()) : null;
        if (b && b.length === f.bytes && await f.sum(0, f.bytes) === md5(b)) break;
        kept = await ask("notsame", [["read", "read_it", 1], ["have", "have_it"]]);
        continue;
      }
      busy("reading", bar, note); tell(0);
      const b = await f.readAll(tell), at = new Date().toISOString().replace(/[-:]|\.\d+/g, ""), name = `esp32_${f.mac.replace(/:/g, "")}_${at}`, sha = await sha256(b);
      const meta = { chip: f.chip, description: f.about, features: [], mac: f.mac, flash_size: f.size, flash_bytes: f.bytes, port: "browser", esptool: DATA.esptool, tool: DATA.version + " onboard", magic: DATA.magic, sha256: sha, bytes: b.length, read_utc: at, blank: b.every(x => x === 255), seconds: f.took, baud: f.pace.map(x => x[1]) };
      const enc = x => new TextEncoder().encode(x), pack = await zip([[name + ".bin", b], [name + ".json", enc(JSON.stringify(meta, null, 2))], [name + ".sha256", enc(`${sha}  ${name}.bin\n`)]]);
      await saved(URL.createObjectURL(pack), name + ".zip", pack.size, () => t(f.pace.length > 1 ? "took_slower" : "took", clock(f.took), f.pace[0][1] / 1000, Math.round((f.pace[1] || [0])[0] * 100), (f.pace[f.pace.length - 1][1]) / 1000));
      break;
    }
    way(2);
    const list = appsOf(B), app = list[+await ask("which", list.map((a, i) => [String(i), [() => el("img", { src: a.picture, alt: "" }), "app_" + a.app]]))];
    way(3);
    busy("writing", bar); tell(0);
    const img = await fetched(app);
    if (!img) throw new Error("image");
    written = true;
    const stayed = await f.write(img, app.address, tell);
    way(4);
    busy("starting", bar); bar.removeAttribute("value");
    await port.setSignals({ dataTerminalReady: false, requestToSend: true });
    await sleep(120);
    await port.setSignals({ dataTerminalReady: false, requestToSend: false });
    await f.close();
    const h = await hear(port, app, () => busy("clock", bar));
    way(6);
    finished(port, B, app, h, stayed);
  } catch (e) {
    await f.close();
    if (!written) await letGo(port);
    if (e.message === "stop") return start();
    if (e.message === "image") return trouble("noimage");
    if (written) return trouble("halfway", String(e.message).slice(0, 120));
    if (e instanceof Lost) return trouble("lost");
    if (/connect|sync/i.test(e.message)) return trouble("silent");
    trouble("wrong", String(e.message).slice(0, 120));
  } finally { port.removeEventListener("disconnect", gone); }
}
async function letGo(port) {                              // a reset, so the board runs what is on it
  try { await port.open({ baudRate: 115200 }); await port.setSignals({ dataTerminalReady: false, requestToSend: true }); await sleep(120); await port.setSignals({ dataTerminalReady: false, requestToSend: false }); await port.close(); } catch (e) { /* gone */ }
}
async function fetched(app) {
  try {
    const r = await fetch(app.file), b = new Uint8Array(await r.arrayBuffer());
    return r.ok && await sha256(b) === app.sha256 ? b : null;
  } catch (e) { return null; }
}
const pick = () => new Promise(yes => { const i = el("input", { type: "file", accept: ".bin" }); i.onchange = () => yes(i.files[0]); i.oncancel = () => yes(null); window.picking = i; i.click(); });
function saved(url, name, size, took) {
  return new Promise((yes, no) => {
    answer = { no };
    let done = false;
    redraw = () => {
      const go = button("go_on", () => { answer = null; yes(); }, { id: "goon", disabled: !done });
      const link = el("a", { href: url, download: name, className: "go", id: "save", textContent: t("save_it", (size / 1048576).toFixed(1)) });
      link.onclick = () => { done = true; go.disabled = false; };
      card(t("save"), [t("save_more"), el("p", { className: "dim", id: "took", textContent: took() }), el("p", { className: "dim", textContent: name })], [el("div", { className: "answers" }, link, go)]);
      $("card").dataset.ask = "save";
    };
    redraw();
  });
}
function finished(port, B, app, h, stayed) {
  redraw = () => {
    const ok = h.check === "passed", key = ok ? "runs" : h.check === "failed" ? "refused" : "quiet";
    card(t(key, t("app_" + app.app)), [t(key + "_more", h.why || ""), ...(ok ? [t(h.clock ? "clock_set" : "clock_not", h.zone || "")] : []), ...(ok && B.touch && !stayed ? [t("corners")] : []), t("way_back")],
      [el("div", { className: "answers" }, button("another", () => install(port, B), { id: "another" }), button("again", start, { id: "again", className: "link" }))]);
    $("card").dataset.ask = key;
    $("card").dataset.clock = h.clock ? h.zone : "";
  };
  redraw();
}

function result(r, B, judged, port) {
  const out = { tool: DATA.version, how: "look", board: B.id, chip: "esp32", marks: judged, seen: r.told, display: r.set || null, ended: r.why || "complete" };
  const text = JSON.stringify(out, null, 2);
  redraw = () => {
    const row = Object.assign(document.createElement("div"), { className: "answers" });
    const copy = Object.assign(document.createElement("button"), { type: "button", className: "go", id: "copy", textContent: t("copy") });
    copy.onclick = async () => { try { await navigator.clipboard.writeText(text); copy.textContent = t("copied"); } catch (e) { copy.textContent = t("notcopied"); } };
    const save = Object.assign(document.createElement("a"), { href: URL.createObjectURL(new Blob([text], { type: "application/json" })), download: "target-xs_look_" + B.id + ".json", textContent: t("save_file"), className: "link" });
    const again = Object.assign(document.createElement("button"), { type: "button", className: "link", id: "again", textContent: t("again") });
    again.onclick = start;
    const can = r.set && fits(r.set, B.display) && appsOf(B).length;
    if (can) { row.append(button("to_app", () => install(port, B), { id: "toapp" })); copy.className = ""; }
    row.append(copy, save, again);
    const T = document.createElement("table"), line = (a, x) => { const tr = T.insertRow(); tr.insertCell().textContent = a; tr.insertCell().textContent = x; };
    const s = r.set, y = x => t(x ? "works" : "doesnot");
    line(t("l_light"), y(r.told.light));
    if (s) {
      line(t("l_picture"), t("works"));
      if (r.told.controller) line(t("l_chip"), t(r.told.controller === "st7789" ? "c_st7789" : "c_other"));
      line(t("l_colours"), t("v_colours", s.color_order.toUpperCase(), t(s.invert ? "inverted" : "notinverted")));
      if (r.told.look) line(t("l_look"), r.told.look);
      if ("touch" in r.told) line(t("l_touch"), y(r.told.touch));
      if (r.told.pale) line(t("l_hold"), t("hold_" + r.told.pale));
      if (r.told.led) line(t("l_led"), t({ yes: "works", colours: "wrong_colours", no: "doesnot" }[r.told.led]));
    }
    card(t(s ? "done" : r.why), [t(s ? can ? "done_app" : "done_more" : r.why + "_more")], [T, row]);
    $("card").dataset.ask = s ? "done" : r.why;
    $("card").dataset.result = text;
  };
  redraw();
}

// ---- "show it on your board": one picture, out of the RAM. The flash is neither read nor written -------------------------
// The one exception is asked for: then the chip itself works out the checksum of its flash, before and after, and says only that.
const show = () => location.hash === "#show";
function greeting(w, h, name) {
  const c = el("canvas", { width: w, height: h }), g = c.getContext("2d"), i = greeting.silk, k = Math.max(w / i.naturalWidth, h / i.naturalHeight), W = i.naturalWidth * k, H = i.naturalHeight * k;
  const u = Math.min(w, h) / 100, now = new Date(), two = n => String(n).padStart(2, "0");
  g.drawImage(i, (w - W) * .54, (h - H) * .49, W, H);
  g.fillStyle = "rgba(4,8,20,.38)"; g.fillRect(0, 0, w, h);
  g.fillStyle = "#fff"; g.textAlign = "center"; g.textBaseline = "middle";
  const line = (s, y, size, bold) => { do g.font = `${bold ? 600 : 400} ${size * u}px system-ui, sans-serif`; while (g.measureText(s).width > w * .94 && --size > 4); g.fillText(s, w / 2, h * y); };
  line(t("pic_hello"), .2, 11, 1);
  line(two(now.getHours()) + ":" + two(now.getMinutes()), .47, 34, 1);
  line(name, .71, 8);
  line(t("pic_ram"), .86, 7.5);
  c.setAttribute("role", "img");
  return c;
}
async function teaser(port, proof) {
  const b = new Board(port), bar = progress(), tell = x => { bar.value = x; };
  const gone = () => { b.gone = true; if (answer) { const a = answer; answer = null; a.no(new Lost()); } };
  port.addEventListener("disconnect", gone);
  let f = null, before = "";
  const sum = async key => { busy(key, bar); bar.removeAttribute("value"); f = new Flash(port); await f.open(); const s = await f.sum(0, f.bytes); await f.close(); f = null; return s; };
  try {
    way(1);
    if (proof) before = await sum("proof_before");
    busy("show_loading", bar); tell(0);
    if (!await b.load(tell, true)) return trouble("notyet", b.chip, { Chip: b.chip });
    const marks = await b.marks(), list = judge(marks, {}), best = list[0];
    if (best.apart.length || list[1] && !list[1].apart.length) return trouble("foreign", best.board.name, best.apart.slice(0, 6).join(", "), measured(marks, b.flash, best));
    const B = best.board, d = B.display, across = d.turn === 90 || d.turn === 270;
    way(2);
    let mx = d.mirror_x, my = d.mirror_y;                 // as boards/esp32/board/disp.c: held across, rows and columns change places
    if (d.turn === 90) mx = !mx;
    if (d.turn === 270) my = !my;
    const [w, h] = across ? [d.h, d.w] : [d.w, d.h], pic = greeting(w, h, B.name);
    await b.say("pins " + B.pins.join(" "));
    await b.say(`disp ${d.mode} 20000 ${(d.bgr ? 8 : 0) | (across ? 0x20 : 0) | (mx ? 0x40 : 0) | (my ? 0x80 : 0)} ${d.invert ? 1 : 0} ${w} ${h}`);
    await b.say("light 1");
    busy("show_sending", bar, el("div", { className: "show" }, pic)); tell(0);
    await b.picture(pic.getContext("2d").getImageData(0, 0, w, h).data, w, h, tell);
    way(4);
    const seen = await ask("shown", [["yes", "shown_yes", 1], ["no", "shown_no"]], { example: () => pic });
    await b.say("rest");
    way(5);
    let after = "";
    if (proof) { await b.close(); after = await sum("proof_after"); await letGo(port); b.ended = true; }
    way(6);
    redraw = () => {
      const lines = [t(seen === "yes" ? "back_more" : "back_no")], row = el("div", { className: "answers" }, button(seen === "yes" ? "to_look" : "to_test", () => { location.hash = ""; }, { id: "tolook" }), button("show_again", start, { id: "again", className: "link" }));
      if (proof) lines.push(el("p", { id: "proof", className: before === after ? "" : "bad", textContent: t(before === after ? "proof_same" : "proof_other", before, after) }));
      card(t("back"), lines, [row]);
      $("card").dataset.ask = "back";
    };
    redraw();
  } catch (e) {
    if (f) await f.close();
    if (e.message === "stop") return start();
    if (b.gone || e instanceof Lost) return trouble("lost");
    if (/open|busy|access/i.test(e.message) && e.name !== "Error") return trouble("busy");
    if (/connect|sync/i.test(e.message)) return trouble("silent");
    trouble("wrong", String(e.message).slice(0, 120));
  } finally {
    port.removeEventListener("disconnect", gone);
    if (!b.ended) { if (b.line && b.line.baudrate) await b.end(); else await letGo(port); }
  }
}

function start() {
  way(0);
  redraw = () => {
    const can = "serial" in navigator, go = Object.assign(document.createElement("button"), { type: "button", className: "go", id: "go", textContent: t("connect"), disabled: !can });
    go.onclick = run;
    const row = Object.assign(document.createElement("div"), { className: "answers" });
    row.append(go);
    const bad = can ? [] : [el("p", { className: "bad", textContent: t("noserial") })];
    if (show()) {
      go.textContent = t("show_go");
      const box = el("input", { type: "checkbox", id: "prove" }), names = DATA.boards.map(b => b.name).filter((x, i, a) => a.indexOf(x) === i).join(", ");
      card(t("show"), [t("show_1"), t("show_2"), el("details", {}, el("summary", { textContent: t("show_how") }), ...["show_how_1", "show_how_2", "show_how_3"].map(k => el("p", { textContent: t(k) }))), t("show_boards", names), ...bad],
        [el("label", { className: "box" }, box, el("span", { textContent: t("show_proof") })), row]);
    } else card(t("hello"), [t("hello_1"), t("hello_2"), ...bad], [row]);
    $("card").dataset.ask = "start";
  };
  redraw();
}
// a board we do not know: what was measured, in plain sight, and a way to give it to us. Nothing is sent from here: the person does it, at GitHub.
const given = {};
function share(facts) {
  const field = k => {
    const i = el("input", { type: "text", id: "my_" + k, autocomplete: "off", value: given[k] || "" }), x = el("button", { type: "button", className: "clear", textContent: "×", ariaLabel: t("clear") });
    i.oninput = () => { given[k] = i.value; fill(); };
    x.onclick = () => { i.value = given[k] = ""; i.focus(); fill(); };
    return el("label", { className: "field" }, el("span", { textContent: t(k) }), el("span", { className: "line" }, i, x));
  };
  const pre = el("pre", { id: "facts" }), go = el("a", { className: "go", id: "give", target: "_blank", rel: "noopener", textContent: t("share_go") });
  const copy = el("button", { type: "button", className: "link", id: "copyfacts", textContent: t("copy") });
  const text = () => ["Board: " + (given.share_name || "?").trim(), "Product page or schematic: " + (given.share_link || "?").trim(), ...Object.entries(facts).map(([k, v]) => k + ": " + v), DATA.version].join("\n");
  function fill() {
    pre.textContent = text();
    go.href = "https://github.com/artkeller/Target-XS/issues/new?" + new URLSearchParams({ title: "New board: " + (given.share_name || "?").trim(), body: "```\n" + text() + "\n```\nI give these data free (CC0 1.0)." });
  }
  copy.onclick = async () => { try { await navigator.clipboard.writeText(text()); copy.textContent = t("copied"); } catch (e) { copy.textContent = t("notcopied"); } };
  fill();
  return el("section", { id: "share" }, el("h2", { textContent: t("share") }), el("p", { textContent: t("share_1") }), field("share_name"), field("share_link"), pre, el("p", { textContent: t("share_2") }), el("div", { className: "answers" }, go, copy));
}
function trouble(key, ...a) {
  const facts = a.length && typeof a[a.length - 1] === "object" ? a.pop() : null;
  way(0);
  redraw = () => {
    const b = Object.assign(document.createElement("button"), { type: "button", className: "go", id: "again", textContent: t("again") });
    b.onclick = start;
    const row = Object.assign(document.createElement("div"), { className: "answers" });
    row.append(b);
    card(t(key, ...a), [t(key + "_more", ...a)], facts ? [share(facts), row] : [row]);
    $("card").dataset.ask = key;
  };
  redraw();
}

async function run() {
  let port;
  const teasing = show(), prove = teasing && $("prove").checked;
  try { port = await navigator.serial.requestPort(); } catch (e) { return; }
  if (teasing) return teaser(port, prove);
  const b = new Board(port);
  const gone = () => { b.gone = true; if (answer) { const a = answer; answer = null; a.no(new Lost()); } };
  port.addEventListener("disconnect", gone);
  const bar = Object.assign(document.createElement("progress"), { max: 1, value: 0 });
  redraw = () => { card(t("loading"), [t("loading_more")], [bar]); $("card").dataset.ask = "loading"; };
  redraw();
  try {
    if (!await b.load(x => { bar.value = x; })) return trouble("notyet", b.chip, { Chip: b.chip });
    const marks = await b.marks(), list = judge(marks, b.flash), best = list[0], alone = best.apart.length === 0 && (!list[1] || list[1].apart.length > 0);
    if (!alone) return trouble("foreign", best.board.name, best.apart.slice(0, 6).join(", "), measured(marks, b.flash, best));
    const B = best.board;
    await b.say("hello");
    // a board that always comes with the same display may go on at once; another one is looked at first
    if (await ask(B.known ? "known" : "found", [["go", "begin", 1], ...(B.known && !B.display.varies && appsOf(B).length ? [["skip", "skip"]] : [])], { words: [B.name] }) === "skip") { await b.end(); return install(port, B); }
    const r = await look(b, B);
    await b.say("rest");
    result(r, B, { pins: marks.pins, ...b.flash }, port);
  } catch (e) {
    if (e.message === "stop") return start();
    if (b.gone || e instanceof Lost) return trouble("lost");
    if (/open|busy|access/i.test(e.message) && e.name !== "Error") return trouble("busy");
    if (/connect|sync/i.test(e.message)) return trouble("silent");
    trouble("wrong", String(e.message).slice(0, 120));
  } finally {
    port.removeEventListener("disconnect", gone);
    await b.end();
  }
}
$("lang").onclick = () => { lang = lang === "de" ? "en" : "de"; words(); redraw(); };
function words() { document.documentElement.lang = lang; $("lang").textContent = t("lang"); $("state").textContent = t("state"); document.title = "Target-XS: " + t(show() ? "show" : "hello"); }
addEventListener("hashchange", () => { if (["start", "back"].includes($("card").dataset.ask)) { words(); start(); } });
greeting.silk = Object.assign(new Image(), { src: DATA.silk });
words();
start();
