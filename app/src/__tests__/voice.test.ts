import { createHash } from "node:crypto";
import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { eventForTransition, initialVoice, pickPhrase, PHRASES } from "../voice";

describe("voice", () => {
  it("ordnet Phasenwechsel Ereignissen zu", () => {
    expect(eventForTransition("SCHAUEN", "ANFAHRT")).toBe("gesehen");
    expect(eventForTransition("ANFAHRT", "BELOHNUNG")).toBe("leckerli");
    expect(eventForTransition("AUS", "SUCHEN")).toBe("start");
    expect(eventForTransition("SUCHEN", "SCHAUEN")).toBeNull();
    expect(eventForTransition("ANFAHRT", "ANFAHRT")).toBeNull();
  });

  it("haelt Abstand und wiederholt nicht denselben Spruch", () => {
    let s = initialVoice();
    let p: string | null;
    [s, p] = pickPhrase(s, "gesehen", 0, () => 0);
    expect(p).toBe(PHRASES.gesehen[0]);
    [s, p] = pickPhrase(s, "gesehen", 10_000, () => 0);
    expect(p).toBeNull();                       // Cooldown
    [s, p] = pickPhrase(s, "gesehen", 70_000, () => 0);
    expect(p).toBe(PHRASES.gesehen[1]);         // nicht zweimal derselbe
  });

  it("Leckerli wird immer angesagt", () => {
    let s = initialVoice();
    let p: string | null;
    [s, p] = pickPhrase(s, "gesehen", 0);
    [s, p] = pickPhrase(s, "leckerli", 500);
    expect(p).not.toBeNull();
    [s, p] = pickPhrase(s, "leckerli", 600);
    expect(p).not.toBeNull();
  });

  it("hat für jeden Spruch eine Gradium-Aufnahme", () => {
    const map = readFileSync(join(__dirname, "../voiceClips.ts"), "utf8");
    for (const phrase of Object.values(PHRASES).flat()) {
      const id = createHash("sha1").update(phrase).digest("hex").slice(0, 10);
      expect(existsSync(join(__dirname, `../../assets/voice/${id}.m4a`)), phrase).toBe(true);
      expect(map, phrase).toContain(`${JSON.stringify(phrase)}: require("../assets/voice/${id}.m4a")`);
    }
  });
});
