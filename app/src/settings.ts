import AsyncStorage from "@react-native-async-storage/async-storage";
import type { Rotation } from "./vision";
import type { LimiterState } from "./treatLimiter";

export interface Settings {
  minIntervalMin: number;   // Minuten zwischen zwei Leckerlis
  maxPerDay: number;
  overrideTimeoutS: number; // so lange hat die Fernbedienung nach der letzten Eingabe Vorrang
  rotation: Rotation;       // Kamera-Drehung
  mirror: boolean;          // Kamerabild gespiegelt
  bumpG: number;            // Stoss-Schwelle in g
  voice: boolean;           // Sprueche ansagen
}

export const DEFAULT_SETTINGS: Settings = {
  minIntervalMin: 20, maxPerDay: 8, overrideTimeoutS: 10, rotation: 0, mirror: false, bumpG: 0.6, voice: true,
};

const KEY = "mochi.settings.v1";
const LKEY = "mochi.limiter.v1";

export async function loadSettings(): Promise<Settings> {
  try {
    const raw = await AsyncStorage.getItem(KEY);
    return raw ? { ...DEFAULT_SETTINGS, ...JSON.parse(raw) } : DEFAULT_SETTINGS;
  } catch { return DEFAULT_SETTINGS; }
}
export const saveSettings = (s: Settings) => AsyncStorage.setItem(KEY, JSON.stringify(s)).catch(() => undefined);

export async function loadLimiter(): Promise<LimiterState | null> {
  try { const raw = await AsyncStorage.getItem(LKEY); return raw ? JSON.parse(raw) : null; } catch { return null; }
}
export const saveLimiter = (s: LimiterState) => AsyncStorage.setItem(LKEY, JSON.stringify(s)).catch(() => undefined);
