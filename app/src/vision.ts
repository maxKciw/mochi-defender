// Umrechnung der Vision-Treffer ins Fahrzeugbild.
//
// Apple Vision liefert boundingBox normiert (0..1), Ursprung unten links, bezogen
// auf das Kamerabild. Je nachdem, wie die Kamera im Grill eingebaut ist, ist das
// Bild gedreht oder gespiegelt. Die Einstellung "Kamera-Drehung" gleicht das aus.

export type Rotation = 0 | 90 | 180 | 270;

export interface RawBox { x: number; y: number; width: number; height: number } // Vision-Koordinaten
export interface RawDetection { label: string; confidence: number; box: RawBox }

/** Treffer aus Sicht des Fahrzeugs: cx 0 = ganz links, 1 = ganz rechts; size = Hoehe im Bild (0..1). */
export interface Target { cx: number; size: number; confidence: number }

export function toTarget(d: RawDetection, rotation: Rotation, mirror: boolean): Target {
  const { x, y, width, height } = d.box;
  // Mittelpunkt in Bildkoordinaten (Ursprung oben links)
  let cx = x + width / 2;
  let cy = 1 - (y + height / 2);
  let w = width, h = height;
  switch (rotation) {
    case 90: [cx, cy, w, h] = [1 - cy, cx, h, w]; break;
    case 180: [cx, cy] = [1 - cx, 1 - cy]; break;
    case 270: [cx, cy, w, h] = [cy, 1 - cx, h, w]; break;
  }
  if (mirror) cx = 1 - cx;
  return { cx, size: h, confidence: d.confidence };
}

/** Bester Hunde-Treffer oder null. */
export function bestDog(dets: RawDetection[], rotation: Rotation, mirror: boolean, minConfidence = 0.5): Target | null {
  const dogs = dets
    .filter((d) => d.label.toLowerCase() === "dog" && d.confidence >= minConfidence)
    .map((d) => toTarget(d, rotation, mirror))
    .sort((a, b) => b.size * b.confidence - a.size * a.confidence);
  return dogs[0] ?? null;
}
