// Protokoll zwischen iPhone und Core Board: Textzeilen ueber WebSocket im WLAN des Autos.
// Muss zu firmware/app/mochi_logic.py und mochi_ws.py passen.

export const CAR_SSID = "Mochi-Defender";
export const CAR_URL = "ws://192.168.4.1/";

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
