import { describe, expect, it } from "vitest";
import { bestDog, toTarget } from "../vision";

const det = (x: number, y: number, w: number, h: number, label = "Dog", confidence = 0.9) =>
  ({ label, confidence, box: { x, y, width: w, height: h } });

describe("vision", () => {
  it("Mitte und Groesse ohne Drehung", () => {
    const t = toTarget(det(0.1, 0.2, 0.2, 0.4), 0, false);
    expect(t.cx).toBeCloseTo(0.2);
    expect(t.size).toBeCloseTo(0.4);
  });
  it("Spiegeln und 180 Grad", () => {
    expect(toTarget(det(0.1, 0.2, 0.2, 0.4), 0, true).cx).toBeCloseTo(0.8);
    expect(toTarget(det(0.1, 0.2, 0.2, 0.4), 180, false).cx).toBeCloseTo(0.8);
  });
  it("90 Grad tauscht Breite und Hoehe", () => {
    const t = toTarget(det(0.1, 0.2, 0.2, 0.4), 90, false);
    expect(t.size).toBeCloseTo(0.2);
  });
  it("nimmt den besten Hund, ignoriert Katzen", () => {
    const best = bestDog([det(0, 0, 0.1, 0.1), det(0.5, 0, 0.3, 0.5), det(0, 0, 0.9, 0.9, "Cat")], 0, false);
    expect(best?.size).toBeCloseTo(0.5);
    expect(bestDog([det(0, 0, 0.5, 0.5, "Dog", 0.2)], 0, false)).toBeNull();
  });
});
