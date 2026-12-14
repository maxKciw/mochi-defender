import { describe, expect, it } from "vitest";
import { AutoInput, AutoState, DEFAULT_AUTO as C, initialAuto, step } from "../autonomy";

const base = (now: number, over: Partial<AutoInput> = {}): AutoInput =>
  ({ now, enabled: true, carMode: "AUTO", target: null, bump: false, treatAllowedInMs: 0, ...over });

function run(s: AutoState, inputs: AutoInput[]) {
  const outs = [];
  for (const i of inputs) { const r = step(s, i); s = r[0]; outs.push(r[1]); }
  return { s, outs };
}

describe("autonomy", () => {
  it("aus oder Fernbedienung: sendet nichts", () => {
    expect(step(initialAuto(0), base(0, { enabled: false }))[1].drive).toBeNull();
    const [s, o] = step(initialAuto(0), base(0, { carMode: "MANUAL" }));
    expect(s.phase).toBe("PAUSE_FERNBEDIENUNG");
    expect(o.drive).toBeNull();
  });

  it("sucht durch Drehen auf der Stelle, dann schauen", () => {
    let [s, o] = step(initialAuto(0), base(0));
    expect(s.phase).toBe("SUCHEN");
    expect(o.drive![0]).toBe(-o.drive![1]);
    [s, o] = step(s, base(C.searchTurnMs + 1));
    expect(s.phase).toBe("SCHAUEN");
    expect(o.drive).toEqual([0, 0]);
  });

  it("faehrt zu Mochi, lenkt zur Mitte und gibt ein Leckerli", () => {
    let { s } = run(initialAuto(0), [base(0), base(10, { target: { cx: 0.8, size: 0.2, confidence: 0.9 } })]);
    expect(s.phase).toBe("ANFAHRT");
    let o;
    [s, o] = step(s, base(20, { target: { cx: 0.8, size: 0.2, confidence: 0.9 } }));
    expect(o.drive![0]).toBeGreaterThan(o.drive![1]); // rechts vom Bild -> nach rechts drehen
    expect(o.drive![0]).toBeGreaterThan(0);
    [s, o] = step(s, base(30, { target: { cx: 0.52, size: 0.6, confidence: 0.9 } }));
    expect(s.phase).toBe("BELOHNUNG");
    expect(o.treat).toBe(true);
    [s, o] = step(s, base(30 + C.rewardHoldMs + 1));
    expect(s.phase).toBe("RUECKZUG");
    [s, o] = step(s, base(40 + C.rewardHoldMs));
    expect(o.drive![0]).toBeLessThan(0);
  });

  it("ohne Freigabe kein Leckerli, nur warten", () => {
    let { s } = run(initialAuto(0), [base(0), base(10, { target: { cx: 0.5, size: 0.3, confidence: 1 } })]);
    const [s2, o] = step(s, base(20, { target: { cx: 0.5, size: 0.7, confidence: 1 }, treatAllowedInMs: 60_000 }));
    expect(s2.phase).toBe("WARTEN");
    expect(o.treat).toBe(false);
  });

  it("verliert Mochi nach Timeout", () => {
    let { s } = run(initialAuto(0), [base(0), base(10, { target: { cx: 0.5, size: 0.3, confidence: 1 } })]);
    let o;
    [s, o] = step(s, base(500));
    expect(s.phase).toBe("ANFAHRT");
    expect(o.drive).toEqual([0, 0]);
    [s] = step(s, base(10 + C.lostAfterMs + 1));
    expect(s.phase).toBe("VERLOREN");
  });

  it("weicht nach Stoss zurueck", () => {
    let { s } = run(initialAuto(0), [base(0)]);
    const [s2, o] = step(s, base(100, { bump: true }));
    expect(s2.phase).toBe("AUSWEICHEN");
    expect(o.drive![0]).toBeLessThan(0);
    expect(s2.turnDir).toBe(-1);
  });

  it("macht nach erfolgloser Suche Pause", () => {
    let s = step(initialAuto(0), base(0))[0];
    let now = 0;
    for (let i = 0; i < C.searchCyclesBeforeRest; i++) {
      now += C.searchTurnMs + 1; s = step(s, base(now))[0];
      now += C.searchLookMs + 1; s = step(s, base(now))[0];
    }
    expect(s.phase).toBe("RUHE");
  });
});
