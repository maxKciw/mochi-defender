import { describe, expect, it } from "vitest";
import { driveCmd, fromBase64, LineBuffer, lightCmd, parseCarLine, timeoutCmd, toBase64 } from "../protocol";

describe("protocol", () => {
  it("baut Befehle wie die Firmware sie erwartet", () => {
    expect(driveCmd(30.4, -250)).toBe("D 30 -100\n");
    expect(timeoutCmd(9999)).toBe("C 600\n");
    expect(lightCmd(0x00ff40)).toBe("L 00ff40\n");
  });
  it("liest Statuszeilen", () => {
    expect(parseCarLine("S AUTO 3 10")).toEqual({ type: "status", mode: "AUTO", treats: 3, timeoutS: 10 });
    expect(parseCarLine("A T 4")).toEqual({ type: "treat", treats: 4 });
    expect(parseCarLine("S FOO 1 2")).toBeNull();
  });
  it("setzt Zeilen aus Bruchstuecken zusammen", () => {
    const b = new LineBuffer();
    expect(b.push("S AU")).toEqual([]);
    expect(b.push("TO 1 10\nA T")).toEqual(["S AUTO 1 10"]);
    expect(b.push(" 2\n")).toEqual(["A T 2"]);
  });
  it("Base64 hin und zurueck", () => {
    for (const s of ["D 30 -20\n", "T\n", "S MANUAL 12 600\n", "a", "ab"]) {
      expect(fromBase64(toBase64(s))).toBe(s);
    }
    expect(toBase64("T\n")).toBe("VAo=");
  });
});
