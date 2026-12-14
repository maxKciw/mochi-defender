import { requireNativeModule } from "expo-modules-core";

export interface NativeDetection {
  label: string;        // "Dog" | "Cat"
  confidence: number;   // 0..1
  box: { x: number; y: number; width: number; height: number }; // Vision-Koordinaten, Ursprung unten links
}

const Native = requireNativeModule<{ detect(path: string): Promise<NativeDetection[]> }>("AnimalDetector");

/** Erkennt Hunde und Katzen in einem Bild (Dateipfad) mit Apple Vision. */
export function detectAnimals(path: string): Promise<NativeDetection[]> {
  return Native.detect(path.replace(/^file:\/\//, ""));
}
