// Begrenzt die Leckerlis: Mindestabstand und Tageshoechstmenge.

export interface LimiterConfig {
  minIntervalMin: number; // Minuten zwischen zwei Leckerlis
  maxPerDay: number;
}

export interface LimiterState {
  day: string;        // YYYY-MM-DD (lokal)
  countToday: number;
  lastAt: number | null; // ms
}

export const dayKey = (now: number): string => {
  const d = new Date(now);
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
};

export const initialLimiter = (now: number): LimiterState => ({ day: dayKey(now), countToday: 0, lastAt: null });

function rollover(s: LimiterState, now: number): LimiterState {
  const day = dayKey(now);
  return day === s.day ? s : { ...s, day, countToday: 0 };
}

/** Millisekunden bis zum naechsten erlaubten Leckerli (0 = jetzt erlaubt, Infinity = heute nicht mehr). */
export function msUntilAllowed(s: LimiterState, cfg: LimiterConfig, now: number): number {
  const st = rollover(s, now);
  if (st.countToday >= cfg.maxPerDay) return Infinity;
  if (st.lastAt === null) return 0;
  return Math.max(0, st.lastAt + cfg.minIntervalMin * 60_000 - now);
}

export function recordTreat(s: LimiterState, now: number): LimiterState {
  const st = rollover(s, now);
  return { day: st.day, countToday: st.countToday + 1, lastAt: now };
}
