// WLAN-Verbindung zum Defender: WebSocket zum Zugangspunkt des Autos.
// Die CyberBrick-Firmware hat kein frei nutzbares Bluetooth, deshalb spannt das
// Auto das WLAN "Mochi-Defender" auf (siehe firmware/app/mochi_ws.py).
import { CarMessage, CAR_URL, parseCarLine } from "./protocol";

export type ConnState = "aus" | "suche" | "verbinde" | "verbunden";

const CONNECT_TIMEOUT_MS = 4000;
const SILENCE_TIMEOUT_MS = 3000;  // das Auto meldet sich alle 0,5 s
const RETRY_MS = 2000;

export class Car {
  private ws: WebSocket | null = null;
  private open = false;
  private stopped = true;
  private lastRx = 0;
  private timer: ReturnType<typeof setTimeout> | null = null;
  private watchdog: ReturnType<typeof setInterval> | null = null;

  constructor(
    private onState: (s: ConnState) => void,
    private onMessage: (m: CarMessage) => void,
    private url: string = CAR_URL,
  ) {}

  start() {
    this.stopped = false;
    this.connect();
    this.watchdog = setInterval(() => {
      if (this.open && Date.now() - this.lastRx > SILENCE_TIMEOUT_MS) this.drop();
    }, 1000);
  }

  private connect() {
    if (this.stopped) return;
    this.onState("suche");
    const ws = new WebSocket(this.url);
    this.ws = ws;
    this.timer = setTimeout(() => { if (this.ws === ws && !this.open) this.drop(); }, CONNECT_TIMEOUT_MS);

    ws.onopen = () => {
      if (this.ws !== ws) return;
      this.open = true;
      this.lastRx = Date.now();
      this.onState("verbunden");
    };
    ws.onmessage = (ev) => {
      if (this.ws !== ws || typeof ev.data !== "string") return;
      this.lastRx = Date.now();
      for (const line of ev.data.split("\n")) {
        const msg = parseCarLine(line);
        if (msg) this.onMessage(msg);
      }
    };
    ws.onclose = () => { if (this.ws === ws) this.drop(); };
    ws.onerror = () => { if (this.ws === ws) this.drop(); };
  }

  /** Trennt die aktuelle Verbindung und versucht es nach kurzer Pause erneut. */
  private drop() {
    const ws = this.ws;
    this.ws = null;
    this.open = false;
    if (this.timer) { clearTimeout(this.timer); this.timer = null; }
    if (ws) {
      ws.onopen = ws.onmessage = ws.onclose = ws.onerror = null;
      try { ws.close(); } catch { /* schon zu */ }
    }
    if (this.stopped) return;
    this.onState("suche");
    this.timer = setTimeout(() => this.connect(), RETRY_MS);
  }

  /** Sendet eine Befehlszeile. */
  send(line: string) {
    if (!this.open || !this.ws) return;
    try { this.ws.send(line); } catch { this.drop(); }
  }

  get connected() { return this.open; }

  stop() {
    this.stopped = true;
    if (this.watchdog) { clearInterval(this.watchdog); this.watchdog = null; }
    this.drop();
    this.onState("aus");
  }
}
