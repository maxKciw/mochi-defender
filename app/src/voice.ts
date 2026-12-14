// Sprachausgabe: zufaellig gemischte Sprueche je nach Ereignis, offline per iOS-Sprachausgabe.
// Reine Auswahl-Logik (testbar); gesprochen wird in App.tsx mit expo-speech.

import type { Phase } from "./autonomy";

export type VoiceEvent = "gesehen" | "leckerli" | "verloren" | "fernbedienung" | "angestossen" | "pause" | "start";

export const PHRASES: Record<VoiceEvent, string[]> = {
  start: ["Defender ist bereit. Wo ist Mochi?", "Motor läuft. Mochi, ich komme!", "Expedition Büro beginnt."],
  gesehen: ["Mochi! Da bist du ja!", "Hallo Mochi, ich hab dich gesehen!", "Ziel erfasst: ein Dackel.", "Mochi, bleib da, ich komme!", "Na, kleiner Mann?"],
  leckerli: ["Leckerli! Guter Junge, Mochi!", "Lieferung für Mochi!", "Bitteschön, ein Leckerli!", "Das hast du dir verdient!", "Mahlzeit, Mochi!"],
  verloren: ["Wo ist Mochi hin?", "Mochi, wo bist du?", "Hm, gerade warst du noch da."],
  fernbedienung: ["Okay, du fährst.", "Fernsteuerung aktiv."],
  angestossen: ["Hoppla!", "Autsch, Entschuldigung.", "Da stand was im Weg."],
  pause: ["Ich mache kurz Pause.", "Kurze Verschnaufpause."],
};

/** Welches Ereignis passt zum Wechsel von einer Autopilot-Phase in die naechste? */
export function eventForTransition(from: Phase, to: Phase): VoiceEvent | null {
  if (from === to) return null;
  if (to === "ANFAHRT" && from !== "ANFAHRT") return "gesehen";
  if (to === "BELOHNUNG") return "leckerli";
  if (to === "VERLOREN") return "verloren";
  if (to === "PAUSE_FERNBEDIENUNG") return "fernbedienung";
  if (to === "AUSWEICHEN") return "angestossen";
  if (to === "RUHE") return "pause";
  if (from === "AUS" && (to === "SUCHEN" || to === "WARTEN")) return "start";
  return null;
}

export interface VoiceState { lastAt: Partial<Record<VoiceEvent, number>>; lastPhrase: Partial<Record<VoiceEvent, string>>; lastAny: number }
export const initialVoice = (): VoiceState => ({ lastAt: {}, lastPhrase: {}, lastAny: -Infinity });

/** Mindestabstand je Ereignis, damit er nicht nervt. "leckerli" und "angestossen" immer. */
export const COOLDOWN_MS: Record<VoiceEvent, number> = {
  start: 0, gesehen: 60_000, leckerli: 0, verloren: 45_000, fernbedienung: 120_000, angestossen: 5_000, pause: 300_000,
};

/** Waehlt einen Spruch oder null (Cooldown). random() fuer Tests austauschbar. */
export function pickPhrase(
  s: VoiceState, ev: VoiceEvent, now: number, random: () => number = Math.random,
): [VoiceState, string | null] {
  const last = s.lastAt[ev];
  if (last !== undefined && now - last < COOLDOWN_MS[ev]) return [s, null];
  if (ev !== "leckerli" && ev !== "angestossen" && now - s.lastAny < 3000) return [s, null];
  const options = PHRASES[ev].filter((p) => p !== s.lastPhrase[ev]);
  const phrase = options[Math.floor(random() * options.length) % options.length];
  return [{ lastAt: { ...s.lastAt, [ev]: now }, lastPhrase: { ...s.lastPhrase, [ev]: phrase }, lastAny: now }, phrase];
}
