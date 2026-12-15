# Handover: Karosse Defender 90 sauber machen

Stand 15.12.2026. Für einen Agenten, der nur die Karosserie überarbeitet. Sprache mit Max: Deutsch, immer „du“.

## Auftrag

Die Karosse `hardware/stl/karosse_defender90.stl` ist eine automatisch aus einem Render-Modell erzeugte Druckhülle. Sie passt technisch, sieht aber aus der Nähe unsauber aus. Ziel ist eine **saubere, druckbare Karosse**, die genau auf das Chassis passt wie die jetzige.

Was „sauber“ heißt:

- glatte Flächen ohne Voxelstufen (heute 0,3-mm-Raster, sichtbar als Höhenlinien auf Dach und Seiten)
- keine Pocken, Löcher und Reste (kleine Krater auf Türen und Heck, Reste von Leuchten, Scharnieren, Schrauben)
- scharfe, gerade Kanten an Fenstern, Türfugen, Kühlergrill, Stoßstange
- die nach unten gezogenen Schürzen (Seiten, Heck, Front) als gewollte, saubere Flächen statt als senkrecht verlängerte Haut
- links und rechts symmetrisch, außer dem Schnorchel rechts
- dichtes Netz, ein Körper, ohne Fehler im Slicer

Nicht verändern: alle Maße unter „Harte Vorgaben“. Im Zweifel fragen statt raten.

## Was in diesem Ordner liegt

| Pfad | Inhalt |
|---|---|
| `original/1997_land_rover_defender_90.glb` | Vorlage, Render-Modell, 14 MB. **Lizenz ungeprüft**, nicht committen, nicht hochladen |
| `raster/d90_shell_grid.npy` | Raster: `lo` (3 Werte, mm), `shape` (651 × 303 × 272), `P` = 0,3 mm |
| `raster/d90_shell_v1_original.npy` | Hülle direkt aus dem Skript, vor allen Nacharbeiten (gepackte Bits) |
| `raster/d90_shell_v6_aktuell.npy` | Hülle im jetzigen Stand, daraus entstand die STL |
| `skripte/` | Nacharbeits-Skripte in Reihenfolge: `kmag.py` (Magnetsockel), `kschw.py` (Seiten runter), `kend.py`, `kend2.py`, `kend3.py` (Heck und Front runter, Reifen frei, Lücken zu), dazu `heb.py` (Sitz und Abheben prüfen), `seite.py`, `tief.py` (Bilder) |
| `bilder/` | Ansichten des jetzigen Stands |

Im Repo dazu:

- `hardware/scripts/body_d90.py`: Hauptskript GLB → Hülle. Aufruf: `python body_d90.py <glb> <out.stl>`
- `hardware/parts/generate.py`: alle Chassis-Teile als Code, Quelle der Maße
- `hardware/parts/assemble.py`: baut alles zusammen und misst Überschneidungen
- `hardware/stl/karosse_defender90.stl`: aktuelle Karosse, 800.000 Dreiecke, dicht, ein Körper, 75,3 cm³

Die Skripte in `skripte/` enthalten feste Pfade auf einen temporären Arbeitsordner. Vor dem Ausführen die Variable `W` auf `raster/` umstellen und die Dateinamen anpassen.

Raster laden:

```python
g = np.load("d90_shell_grid.npy"); lo = g[:3]; shape = tuple(int(v) for v in g[3:6]); P = float(g[6])
shell = np.unpackbits(np.load("d90_shell_v6_aktuell.npy"))[:np.prod(shape)].reshape(shape).astype(bool)
# Voxelmitte: lo + (index + 0.5) * P
```

## Koordinaten und Maßstab

- X von hinten nach vorne, Y von rechts nach links, Z nach oben. Einheit mm.
- Fahrzeugmitte `YC = 43,94`. Boden bei z ≈ −1,85. Achshöhe `AXLE_Z = 15`.
- Hinterachse `X_REAR = 37,1`, Radstand 125,0, Spur 69,4.
- Die Vorlage wird auf die Spur skaliert und **in der Mitte gestreckt**, damit der Radstand passt (`stretch()` in `body_d90.py`). Die Proportionen weichen deshalb bewusst vom Original ab.
- Die Karosse sitzt 4 mm tiefer als im Modell (`LOWER = 4.0`).
- Im GLB: Bauteile über Namen gefiltert (`KEEP`/`DROP` in `body_d90.py`), Räder heißen `polySurface…`, Achsen dort: Z Länge, X Breite, Y Höhe, Einheit m.

## Harte Vorgaben (Passung zum Chassis)

Innenraum, der frei bleiben muss:

- Kasten x 10,0 bis 185,5, y `YC` ± 34,5, bis z 46,5 komplett frei
- Innenmaße heute: Heckwand innen x ≈ 9, Seitenwände innen y ≈ 8,5 und 79,4 (oberhalb z 22), Frontwand innen x ≈ 185,6, Haube unten z ≈ 47,5
- Wandstärke 2 mm, unten an den Schürzen 1,8 mm
- Die Karosse muss **senkrecht abheben**: über iPhone (67,1 × 138,3 × 7,1 quer liegend), Akku, Platine, Schalter. Prüfung mit `heb.py`.

Magnetsockel, nur Kit-Magnete 4 × 2 mm, Tasche Ø 4,4 × 2,3 tief, Öffnung nach unten:

| Ort | Block (x, y, z) | Magnete bei (x, y) |
|---|---|---|
| Heck rechts | 8,0–21,5 / 7,5–21,5 / 41,8–48,3 | (12,0 / 14,9), (18,0 / 14,9) |
| Heck links | 8,0–21,5 / 66,4–80,4 / 41,8–48,3 | (12,0 / 73,0), (18,0 / 73,0) |
| Front Mitte | 176,0–187,5 / `YC` ± 7,5 / 38,4–47,6 | (181,2 / `YC` − 4,5), (181,2 / `YC` + 4,5) |

Gegenstücke am Chassis: Pads bis z 41,4 hinten und z 38,2 vorne (`MAG3_*` in `generate.py`).

Weitere Aufnahmen, alle in `body_d90.py`:

- Dach: vier Magnettaschen für den Dachträger bei (23,6 / 19,7), (23,6 / 67,7) auf z 86,5 und (101,6 / 19,7), (101,6 / 67,7) auf z 82,3
- Heckwand (x ≈ 7,2): Leiter bei y 69,7, z 46 und 62; Reserverad-Spender bei y `YC` ± 11, z 47; Loch für die Servowelle bei y `YC`, z 47, Ø 6,4 durchgehend
- Kameraloch im Grill: Ø 7,2, y `YC` + 18, z 38, durch die Frontwand
- Radhäuser: hinten Radius 18,0, vorne 18,5 um die Achse; Reifen Ø 33,7, vorne 20,2 breit, hinten 24,7

Schürzen (neu, von Max gewünscht): Seiten zwischen den Radhäusern (x 54 bis 141), Heck (x < 19,5) und Front (x > 187) reichen bis **z 10,5**, die Unterkante der Chassis-Platte. Vorne ist die Schürze dort ausgespart, wo die Reifen bei 30° Einschlag hinkommen (1,5 mm Luft).

## Bekannte Mängel

1. **Voxelstufen** auf allen schrägen und gewölbten Flächen.
2. **Pocken und Krater** auf Türen, Seiten und Heck, Reste kleiner Anbauteile.
3. **Schürzen** sind nur die untere Haut senkrecht nach unten kopiert. Am Heck gibt es Stufen unter Leuchten und Leiter-Sockeln, an der Front folgt die Schürze dem Umriss der Stoßstange.
4. **Vordere Radhäuser zu eng**: bei Lenkeinschlag schneiden die Reifen die Karosse, 20 mm³ bei 15°, 54 mm³ bei 28°. Bestand schon vor den Schürzen. Radhaus vorne nach vorne und hinten aufweiten.
5. **Spalt an der A-Säule** auf beiden Seiten, stammt aus der Vorlage.
6. **Rechte vordere Seitenscheibe** wurde von links gespiegelt geflickt, die Kante am Schnorchel ist unsauber.
7. **Netz**: die Vereinfachung erzeugt leicht Kanten mit vier Flächen. Der jetzige Stand ist nur mit stärkerer Glättung (Sigma 0,9 statt 0,6) und 800.000 Dreiecken dicht geworden, dadurch sind Details etwas weicher.
8. `body_d90.py` enthält die Schritte für Heck und Front (`kend*.py`) noch nicht und wurde nach den letzten Änderungen nicht komplett neu durchgelaufen. Die STL entstand durch Nacharbeit am gespeicherten Raster.
9. **Offene Kerbe an der hinteren rechten Ecke** über der Schürze neben der Rückleuchte (x ≈ 13 bis 19, z ≈ 28 bis 36), dort sieht man ins Innere. Siehe `bilder/karosse_tief_hinten.png`.
10. Karosse streift die **alte, bereits gedruckte Platte** leicht (7,6 mm³), sie passt sauber nur zur überarbeiteten Platte `chassis.stl`.

## Empfohlener Weg

Das Voxel-Verfahren stößt an seine Grenze. Zwei sinnvolle Wege:

- **A, sauber neu aufbauen:** die Außenhaut aus dem GLB als Flächenmodell übernehmen (Teile nach `KEEP`), Löcher schließen, mit einem Offset von 2 mm nach innen eine Wand erzeugen, Innenraum und Aufnahmen per boolescher Operation (z. B. `manifold3d`) mit den Maßen oben einsetzen. Ergibt glatte Flächen und scharfe Kanten.
- **B, Raster verfeinern:** Raster auf 0,15 mm, danach Glättung, die Kanten erhält (z. B. Taubin), Schürzen und Radhäuser als saubere analytische Körper einsetzen statt Voxel zu kopieren.

Empfehlung: A, weil B die Stufen nur verkleinert.

## Abnahme

Vor der Übergabe an Max müssen alle Punkte stimmen:

- `trimesh`: dicht, ein Körper, keine Kante mit mehr oder weniger als zwei Flächen
- `python parts/assemble.py` aus `hardware/`: Karosse gegen Chassis höchstens 0,3 mm³ (bekannter Kontakt an der iPhone-Klemme), alles andere 0
- `heb.py` aus `hardware/`: Sitz 0 außer Chassis 0,3; Abheben 2 bis 90 mm höchstens 0,3 mm³
- Lenkeinschlag ±28°: Vorderreifen gegen Karosse 0 mm³
- Bilder von der Seite, schräg vorne, schräg hinten und von unten für Max
- druckbar auf Bambu Lab P2S, 256 × 256 mm, Karosse steht auf den Schürzen, Dach nach oben

## Regeln

- Nichts drucken, committen oder pushen ohne Max' OK.
- Vorlage und abgeleitete STL nicht veröffentlichen, solange die Lizenz ungeprüft ist.
- Keine Magnete zukaufen, nur Kit-Magnete 4 × 2 mm. Max braucht für die Karosse 12 Stück.
- Chassis nicht umbauen. Wenn eine Vorgabe der Karosse im Weg steht, Max fragen.
- Python-Umgebung braucht: `numpy`, `scipy`, `scikit-image`, `trimesh`, `manifold3d`, `fast_simplification`.
