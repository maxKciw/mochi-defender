import { describe, expect, it } from "vitest";
import { initialLimiter, msUntilAllowed, recordTreat } from "../treatLimiter";

const cfg = { minIntervalMin: 10, maxPerDay: 2 };
const t0 = new Date(2026, 11, 14, 9, 0).getTime();

describe("treatLimiter", () => {
  it("Abstand und Tageslimit", () => {
    let s = initialLimiter(t0);
    expect(msUntilAllowed(s, cfg, t0)).toBe(0);
    s = recordTreat(s, t0);
    expect(msUntilAllowed(s, cfg, t0 + 60_000)).toBe(9 * 60_000);
    s = recordTreat(s, t0 + 11 * 60_000);
    expect(msUntilAllowed(s, cfg, t0 + 30 * 60_000)).toBe(Infinity);
  });
  it("neuer Tag setzt zurueck", () => {
    let s = recordTreat(recordTreat(initialLimiter(t0), t0), t0 + 20 * 60_000);
    const tomorrow = new Date(2026, 11, 15, 8, 0).getTime();
    expect(msUntilAllowed(s, cfg, tomorrow)).toBe(0);
    s = recordTreat(s, tomorrow);
    expect(s.countToday).toBe(1);
  });
});
