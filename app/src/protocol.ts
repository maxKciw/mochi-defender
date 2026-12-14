// BLE-Protokoll zwischen iPhone und Core Board (Nordic UART Service).
// Muss zu firmware/app/mochi_logic.py passen.

export const UART_SERVICE = "6E400001-B5A3-F393-E0A9-E50E24DCCA9E";
export const UART_RX = "6E400002-B5A3-F393-E0A9-E50E24DCCA9E"; // iPhone schreibt
export const UART_TX = "6E400003-B5A3-F393-E0A9-E50E24DCCA9E"; // Auto meldet
export const DEVICE_NAME = "Mochi-Defender";

export type CarMode = "MANUAL" | "AUTO" | "IDLE";

export type CarMessage =
  | { type: "status"; mode: CarMode; treats: number; timeoutS: number }
  | { type: "treat"; treats: number };

const clamp = (v: number, lo: number, hi: number) => Math.min(hi, Math.max(lo, v));

export function driveCmd(left: number, right: number): string {
  return `D ${Math.round(clamp(left, -100, 100))} ${Math.round(clamp(right, -100, 100))}\n`;
}
export const treatCmd = (): string => "T\n";
export const pingCmd = (): string => "P\n";
export function timeoutCmd(seconds: number): string {
  return `C ${Math.round(clamp(seconds, 1, 600))}\n`;
}
export function lightCmd(rgb: number): string {
  return `L ${(rgb & 0xffffff).toString(16).padStart(6, "0")}\n`;
}

export function parseCarLine(line: string): CarMessage | null {
  const p = line.trim().split(/\s+/);
  if (p[0] === "S" && p.length === 4 && ["MANUAL", "AUTO", "IDLE"].includes(p[1])) {
    return { type: "status", mode: p[1] as CarMode, treats: Number(p[2]), timeoutS: Number(p[3]) };
  }
  if (p[0] === "A" && p[1] === "T" && p.length === 3) {
    return { type: "treat", treats: Number(p[2]) };
  }
  return null;
}

/** Sammelt Notify-Bruchstuecke zu ganzen Zeilen. */
export class LineBuffer {
  private buf = "";
  push(chunk: string): string[] {
    this.buf += chunk;
    const lines = this.buf.split("\n");
    this.buf = lines.pop() ?? "";
    if (this.buf.length > 256) this.buf = "";
    return lines.filter((l) => l.trim().length > 0);
  }
}

// Base64 (ASCII) – react-native-ble-plx erwartet Base64-Strings.
const B64 = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";

export function toBase64(text: string): string {
  let out = "";
  for (let i = 0; i < text.length; i += 3) {
    const a = text.charCodeAt(i), b = text.charCodeAt(i + 1), c = text.charCodeAt(i + 2);
    const n = (a << 16) | ((b || 0) << 8) | (c || 0);
    out += B64[(n >> 18) & 63] + B64[(n >> 12) & 63];
    out += i + 1 < text.length ? B64[(n >> 6) & 63] : "=";
    out += i + 2 < text.length ? B64[n & 63] : "=";
  }
  return out;
}

export function fromBase64(b64: string): string {
  const clean = b64.replace(/[^A-Za-z0-9+/]/g, "");
  let out = "";
  for (let i = 0; i < clean.length; i += 4) {
    const n = (B64.indexOf(clean[i]) << 18) | (B64.indexOf(clean[i + 1]) << 12) |
      ((B64.indexOf(clean[i + 2]) & 63) << 6) | (B64.indexOf(clean[i + 3]) & 63);
    out += String.fromCharCode((n >> 16) & 255);
    if (clean[i + 2] !== undefined) out += String.fromCharCode((n >> 8) & 255);
    if (clean[i + 3] !== undefined) out += String.fromCharCode(n & 255);
  }
  return out;
}
