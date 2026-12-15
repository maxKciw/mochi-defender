# Mochi Defender

Ein Land Rover Defender 90 als Modellauto, der im Büro lebt, Bürohund Mochi findet und ihm Leckerlis gibt. Fahren kann er von selbst, er lässt sich aber jederzeit mit der Fernbedienung übernehmen.

Gebaut mit dem **Bambu Lab CyberBrick Ultimate Kit**, gedruckt auf einem **Bambu Lab P2S**. Als Gehirn dient ein altes **iPhone 6s**.

> **Stand 15.12.2026:** Umbau vom Defender 110 auf den kürzeren Defender 90 mit echter Lenkung. Gedruckt und getestet sind die erste Chassis-Platte, Getriebe und Felgen. Achsschenkel und Spurstange sind im Druck. Die überarbeitete Platte und die Karosse sind noch nicht gedruckt. Die Bauanleitung in `docs/` ist noch auf dem alten Stand.

![Defender 90 von vorne](hardware/previews/karosse_tief_vorne.png)

| | |
|---|---|
| ![Von der Seite](hardware/previews/karosse_tief_seite.png) | ![Von hinten](hardware/previews/karosse_tief_hinten.png) |
| ![Chassis-Platte mit Technikdeck und iPhone](hardware/previews/platte_3_schraeg.png) | ![Lenkung: Horn und Spurstange](hardware/previews/lenkung_horn_schraeg.png) |

### Ältere Bilder (Defender 110, erster Entwurf)

![Defender mit Dachträger und Box](hardware/previews/zusammenbau_vorne.png)

| | |
|---|---|
| ![Heck mit Leiter und Reserverad-Spender](hardware/previews/zusammenbau_hinten.png) | ![Innenleben: Chassis, iPhone, Spender](hardware/previews/zusammenbau_innen.png) |

### Nur die Karosse

| | |
|---|---|
| ![Seite](hardware/previews/seite.png) | ![Hinten rechts](hardware/previews/hinten-rechts.png) |
| ![Oben](hardware/previews/oben.png) | ![Unten, offener Boden](hardware/previews/unten.png) |

## Die Idee

- **Autonom:** Die Kamera vom iPhone erkennt Mochi. Der Defender fährt hin und gibt ein Leckerli aus.
- **Übernehmbar:** Sobald jemand die CyberBrick-Fernbedienung benutzt, hat sie Vorrang. Kommt eine Weile kein Input mehr, fährt der Defender wieder selbst.
- **Leckerli-Spender im Reserverad:** Hinten am Heck sitzt das Reserverad. Darin ist ein Vorrat für 2 bis 3 mm kleine Pellets. Eine Fächerscheibe gibt pro Bewegung genau eines frei. Aufgefüllt wird über die magnetische Radkappe.
- **Modular:** Auf dem Dach und am Heck sitzen Magnetaufnahmen. Dort lassen sich Dachreling, Box, Leiter und anderes Zubehör anflanschen.

## Karosse

| Eigenschaft | Wert |
|---|---|
| Vorbild | Land Rover Defender 90 (1997) |
| Maßstab | Auf die Spur des Fahrwerks (69,4 mm) skaliert und in der Mitte gestreckt, damit der Radstand von 125 mm passt und das iPhone hineingeht |
| Maße | 189,3 × 84,3 × 76,5 mm (L × B × H), passt am Stück auf die P2S-Platte |
| Wandstärke | 2 mm, Boden offen |
| Schürzen | Seiten, Heck und Front reichen bis zur Unterkante der Chassis-Platte, 12 mm über Grund |
| Befestigung | sechs Kit-Magnete 4 × 2 mm in der Karosse, sechs im Chassis; die Karosse hebt senkrecht ab |
| Datei | [`hardware/stl/karosse_defender90.stl`](hardware/stl/karosse_defender90.stl) |

Die Karosse ist technisch passend, aber noch nicht sauber: Voxelstufen, kleine Krater, vordere Radhäuser bei vollem Lenkeinschlag zu eng. Auftrag und alle Daten dafür stehen in [`hardware/handover_karosse/HANDOVER.md`](hardware/handover_karosse/HANDOVER.md).

### Schnittstellen in der Karosse

Koordinaten in der STL in mm. X läuft von hinten (0) nach vorne, Y von der rechten zur linken Fahrzeugseite, Z nach oben. Fahrzeugmitte Y = 43,94.

| Was | Anzahl | Position (ca.) | Art |
|---|---|---|---|
| Magnete zum Chassis, Heck | 4 | X 12 / 18, Y 14,9 / 73,0, Unterkante Z 41,8 | Tasche Ø 4,4 × 2,3 mm für Kit-Magnet 4 × 2 mm |
| Magnete zum Chassis, Front | 2 | X 181,2, Mitte ± 4,5 mm, Unterkante Z 38,4 | Tasche Ø 4,4 × 2,3 mm |
| Dach-Magnete | 4 | X 23,6 / 101,6, Y 19,7 / 67,7, Oberkante Z ≈ 86,5 hinten und 82,3 vorne | Tasche Ø 4,4 × 2,3 mm, innen verstärkt |
| Leiter | 2 | Heck, Y 69,7, Z 46 und 62 | Magnettasche Ø 4,4 × 2,3 mm |
| Reserverad-Magnete | 2 | Heck, Mitte ± 11 mm, Z 47 | Magnettasche Ø 4,4 × 2,3 mm |
| Servo-Welle Spender | 1 | Heck, Mitte, Z 47 | Durchgang Ø 6,4 mm |
| Kameraloch | 1 | Kühlergrill, 18 mm neben der Mitte, Z 38 | Durchgang Ø 7,2 mm |

## Drucken

- **Material:** PLA, ruhig in einer Farbe. Details wie Grill und Lampen kann man später anmalen.
- **Profil:** 0,2 mm Schichthöhe, 0,4-mm-Düse, 3 Wände, 10 % Infill.
- **Ausrichtung:** Aufrecht, mit dem offenen Boden auf der Platte.
- **Stützen:** Baumstützen nur ab Platte, für Dach, Spiegel und Radhäuser.
- **Hinweis:** Bambu Studio meldet eventuell kleine Netzfehler. Die automatische Reparatur beim Import reicht.

## Teile

Alle Druckteile liegen in [`hardware/stl/`](hardware/stl/). **Die Bauanleitung steht in [`docs/bauanleitung.md`](docs/bauanleitung.md).** Dort finden sich auch Druckeinstellungen pro Teil, Magnetbelegung und Verkabelung.

| Druckteil | Datei |
|---|---|
| Passtest für Kit-Maße (zuerst drucken) | `00_passtest.stl` |
| Karosse | `karosse_defender90.stl` (alt: `karosse_defender110_1-24.stl`) |
| Chassis-Platte aus einem Stück: Getriebekäfig, Lenkpunkte, Servowand, iPhone-Tablett | `chassis.stl` |
| Technikdeck für Akku, Platine und Schalter, zwei Schrauben | `chassis_technikdeck.stl` |
| Getriebe für die Hinterräder | `getriebe_gehaeuse_unten_x2.stl`, `getriebe_gehaeuse_deckel_x2.stl`, `getriebe_halter.stl` |
| Felgen (hinten auf die Getriebewelle, vorne auf Achsstummel) | `felge_hinten_motor_x2.stl`, `felge_vorne_x2.stl`, zusammen `druckplatte_felgen_x4.stl` |
| Achsschenkel und Spurstange | `achsschenkel_rechts.stl`, `achsschenkel_links.stl`, `spurstange.stl`, zusammen `druckplatte_lenkung.stl` |
| Reserverad-Spender (Rad, Rückplatte, Rotor, Kupplung, Radkappe, Trichter) | `spender_*.stl` |
| Dachträger mit Reling und Magnetraster | `dachtraeger.stl` |
| Leiter | `leiter.stl` |
| Dachbox mit Deckel | `dachbox.stl`, `dachbox_deckel.stl` |

**Antrieb:** Zwei Motoren mit gedrucktem Getriebe treiben die Hinterräder an. **Lenkung:** Ein 180°-Servo steht aufrecht vor der Vorderachse. Sein Horn zeigt nach oben und nimmt über eine Schraube in einem Langloch die Spurstange mit, die beide Achsschenkel schwenkt. Die Spurstange gibt 0,8° Vorspur je Rad. Die Schrauben an Zapfen und Horn nicht festziehen. Ein weiteres Servo betreibt den Leckerli-Spender. Magnete werden keine zugekauft, es reichen die 4 × 2 mm aus dem Kit.

Alle Teile sind parametrisch und werden mit `python3 hardware/parts/generate.py` erzeugt. `python3 hardware/parts/assemble.py` setzt alles zusammen und prüft auf Kollisionen.

## Software

| Teil | Was | Doku |
|---|---|---|
| Firmware | MicroPython fürs Core Board: Fernbedienung mit Vorrang, WLAN zum iPhone, Spender | [`firmware/README.md`](firmware/README.md) |
| App | Expo/TypeScript fürs iPhone 6s: Mochi-Erkennung mit Apple Vision, Autopilot, Leckerli-Grenzen | [`app/README.md`](app/README.md) |

```
iPhone (App)  ── WLAN (WebSocket) ──►  Core Board im Auto  ◄── CyberBrick-Funk ──  Fernbedienung
 Kamera, Vision, Autopilot           Servos, Spender, LEDs                       hat immer Vorrang
```

## Repo-Aufbau

```
hardware/
  parts/      Generator für alle Teile außer der Karosse (Parameter oben in generate.py)
  stl/        druckfertige Teile
  previews/   Vorschaubilder
  scripts/    Pipeline: 3D-Modell (GLB) → hohle, druckbare Karosse
  handover_karosse/  Auftrag, Vorlage und Rasterdaten für die Überarbeitung der Karosse
firmware/     MicroPython fürs CyberBrick Core Board (WLAN, Override-Logik)
app/          iPhone-App (Expo, TypeScript): Mochi-Erkennung und Autonomie
docs/         Notizen
```

## Wie die Karosse entstanden ist

Die Vorlage ist ein Render-Modell des Defender 90. So wie es ist, lässt es sich nicht drucken. `hardware/scripts/body_d90.py` macht daraus eine Druckhülle:

1. Räder, Reserverad, Innenraum und Auspuff abtrennen, auf die Spur skalieren, in der Mitte auf den Radstand strecken
2. In 0,3-mm-Voxel zerlegen und Lücken bis 2,4 mm schließen
3. Hohl machen mit 2 mm Wand, Boden offen, Innenraum für Chassis und iPhone freiräumen
4. Magnetsockel, Servo-Durchgang, Kameraloch und Radhäuser einsetzen
5. Seiten, Heck und Front bis zur Chassis-Platte herunterziehen
6. Zurück in ein Netz wandeln (Marching Cubes) und auf ca. 800.000 Dreiecke vereinfachen

Die Schritte für Heck und Front liegen noch als einzelne Skripte in `hardware/handover_karosse/skripte/`.

## Hinweis zum Modell

Die Vorlage ist ein frei heruntergeladenes 3D-Modell, die Lizenz ist noch nicht geprüft. Die abgeleitete Karosse ist für den privaten Gebrauch gedacht. Bitte nicht verkaufen oder auf Plattformen wie MakerWorld hochladen, bevor die Lizenz geklärt ist. Die Vorlage selbst (`hardware/handover_karosse/original/`) gehört nicht ins Repo.

## Lizenz

Code (Scripts, Firmware, App) steht unter der [MIT-Lizenz](LICENSE). Die 3D-Daten in `hardware/stl/` und die Vorschaubilder sind davon **ausgenommen**, weil sie von einem fremden Modell mit ungeprüfter Lizenz abgeleitet sind.
