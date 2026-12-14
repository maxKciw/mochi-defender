// Autopilot: Mochi suchen, hinfahren, Leckerli geben, Abstand halten.
// Reine Logik ohne React/Hardware – wird in den Tests komplett durchgespielt.
//
// Der Defender hat keine Abstandssensoren. Deshalb faehrt er nur geradeaus,
// wenn er Mochi sieht; beim Suchen dreht er sich nur auf der Stelle.
// Ein Stoss (Beschleunigungssensor im iPhone) fuehrt sofort zum Zurueckweichen.

import type { Target } from "./vision";
import type { CarMode } from "./protocol";

export type Phase =
  | "AUS" | "PAUSE_FERNBEDIENUNG" | "SUCHEN" | "SCHAUEN" | "ANFAHRT" | "VERLOREN"
  | "BELOHNUNG" | "RUECKZUG" | "WARTEN" | "AUSWEICHEN" | "RUHE";

export interface AutoConfig {
  turnSpeed: number;       // Drehen beim Suchen (0..100)
  driveSpeed: number;      // max. Vorwaerts beim Anfahren
  steerGain: number;       // wie stark zur Bildmitte gelenkt wird
  arriveSize: number;      // Mochi ist "da", wenn er so hoch im Bild ist (0..1)
  centerTolerance: number; // erlaubte Abweichung von der Mitte beim Ankommen
  searchTurnMs: number;    // so lange drehen ...
  searchLookMs: number;    // ... dann so lange still halten und schauen
  searchCyclesBeforeRest: number;
  restMs: number;          // Pause nach erfolgloser Suche (Akku schonen)
  lostAfterMs: number;     // so lange darf Mochi aus dem Bild sein
  rewardHoldMs: number;
  retreatMs: number;
  bumpBackMs: number;
}

export const DEFAULT_AUTO: AutoConfig = {
  turnSpeed: 28, driveSpeed: 40, steerGain: 60, arriveSize: 0.55, centerTolerance: 0.18,
  searchTurnMs: 900, searchLookMs: 1200, searchCyclesBeforeRest: 12, restMs: 90_000,
  lostAfterMs: 1500, rewardHoldMs: 3000, retreatMs: 900, bumpBackMs: 700,
};

export interface AutoState {
  phase: Phase;
  since: number;         // Beginn der Phase (ms)
  lastSeen: number | null;
  cycles: number;        // Suchzyklen seit letztem Sichtkontakt
  turnDir: 1 | -1;       // Drehrichtung beim Suchen
}

export interface AutoInput {
  now: number;
  enabled: boolean;
  carMode: CarMode | null;  // null = nicht verbunden
  target: Target | null;    // bester Hunde-Treffer dieses Frames
  bump: boolean;
  treatAllowedInMs: number; // 0 = jetzt erlaubt
}

export interface AutoOutput {
  drive: [number, number] | null;  // null = nichts senden (Auto bleibt stehen / Fernbedienung)
  treat: boolean;
  color: number;                   // Statuslicht
}

export const initialAuto = (now: number): AutoState => ({ phase: "AUS", since: now, lastSeen: null, cycles: 0, turnDir: 1 });

const COLORS: Record<Phase, number> = {
  AUS: 0x000000, PAUSE_FERNBEDIENUNG: 0x0040ff, SUCHEN: 0x00ff40, SCHAUEN: 0x00ff40, ANFAHRT: 0xffc000,
  VERLOREN: 0xff8000, BELOHNUNG: 0xff00c0, RUECKZUG: 0xff00c0, WARTEN: 0x004010, AUSWEICHEN: 0xff0000, RUHE: 0x002008,
};

const go = (s: AutoState, phase: Phase, now: number, extra: Partial<AutoState> = {}): AutoState =>
  ({ ...s, ...extra, phase, since: now });

export function step(s: AutoState, inp: AutoInput, cfg: AutoConfig = DEFAULT_AUTO): [AutoState, AutoOutput] {
  const { now } = inp;
  const out = (st: AutoState, drive: [number, number] | null, treat = false): [AutoState, AutoOutput] =>
    [st, { drive, treat, color: COLORS[st.phase] }];

  if (!inp.enabled || inp.carMode === null) {
    return out(s.phase === "AUS" ? s : go(s, "AUS", now), null);
  }
  if (inp.carMode === "MANUAL") {
    return out(s.phase === "PAUSE_FERNBEDIENUNG" ? s : go(s, "PAUSE_FERNBEDIENUNG", now), null);
  }
  if (s.phase === "AUS" || s.phase === "PAUSE_FERNBEDIENUNG") {
    s = go(s, inp.treatAllowedInMs > 0 ? "WARTEN" : "SUCHEN", now, { cycles: 0 });
  }
  if (inp.target) s = { ...s, lastSeen: now };
  const t = now - s.since;

  // Stoss hat Vorrang vor allem
  if (inp.bump && s.phase !== "AUSWEICHEN" && s.phase !== "WARTEN" && s.phase !== "RUHE") {
    return out(go(s, "AUSWEICHEN", now, { turnDir: (s.turnDir * -1) as 1 | -1 }), [-cfg.driveSpeed, -cfg.driveSpeed]);
  }

  switch (s.phase) {
    case "SUCHEN": {
      if (inp.target) return out(go(s, "ANFAHRT", now, { cycles: 0 }), [0, 0]);
      if (t >= cfg.searchTurnMs) return out(go(s, "SCHAUEN", now), [0, 0]);
      const v = cfg.turnSpeed * s.turnDir;
      return out(s, [v, -v]);
    }
    case "SCHAUEN": {
      if (inp.target) return out(go(s, "ANFAHRT", now, { cycles: 0 }), [0, 0]);
      if (t >= cfg.searchLookMs) {
        const cycles = s.cycles + 1;
        if (cycles >= cfg.searchCyclesBeforeRest) return out(go(s, "RUHE", now, { cycles: 0 }), [0, 0]);
        return out(go(s, "SUCHEN", now, { cycles }), [0, 0]);
      }
      return out(s, [0, 0]);
    }
    case "ANFAHRT": {
      const tg = inp.target;
      if (!tg) {
        if (s.lastSeen === null || now - s.lastSeen > cfg.lostAfterMs) return out(go(s, "VERLOREN", now), [0, 0]);
        return out(s, [0, 0]);  // kurz weg: stehen bleiben und weiter schauen
      }
      const err = tg.cx - 0.5;
      if (tg.size >= cfg.arriveSize && Math.abs(err) <= cfg.centerTolerance) {
        if (inp.treatAllowedInMs === 0) return out(go(s, "BELOHNUNG", now), [0, 0], true);
        return out(go(s, "WARTEN", now), [0, 0]);
      }
      const closeness = Math.min(1, tg.size / cfg.arriveSize);
      const fwd = tg.size >= cfg.arriveSize ? 0 : cfg.driveSpeed * (1 - 0.6 * closeness);
      const turn = cfg.steerGain * err;
      return out(s, [fwd + turn, fwd - turn]);
    }
    case "VERLOREN":
      return t >= 1000 ? out(go(s, "SUCHEN", now), [0, 0]) : out(s, [0, 0]);
    case "BELOHNUNG":
      return t >= cfg.rewardHoldMs ? out(go(s, "RUECKZUG", now), [0, 0]) : out(s, [0, 0]);
    case "RUECKZUG":
      return t >= cfg.retreatMs ? out(go(s, "WARTEN", now), [0, 0]) : out(s, [-cfg.driveSpeed * 0.6, -cfg.driveSpeed * 0.6]);
    case "AUSWEICHEN":
      if (t < cfg.bumpBackMs) return out(s, [-cfg.driveSpeed, -cfg.driveSpeed]);
      return out(go(s, "SUCHEN", now), [0, 0]);
    case "WARTEN":
      // Leckerli noch gesperrt: stehen bleiben, gelegentlich weiter beobachten
      return inp.treatAllowedInMs === 0 ? out(go(s, "SUCHEN", now, { cycles: 0 }), [0, 0]) : out(s, [0, 0]);
    case "RUHE":
      return t >= cfg.restMs ? out(go(s, "SUCHEN", now), [0, 0]) : out(s, [0, 0]);
    default:
      return out(s, [0, 0]);
  }
}
