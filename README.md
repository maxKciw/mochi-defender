# Mochi Defender

Ein Land Rover Defender 110 im Maßstab **1:24**, der im Büro lebt, Bürohund Mochi findet und ihm Leckerlis gibt. Fahren kann er von selbst, er lässt sich aber jederzeit mit der Fernbedienung übernehmen.

Gebaut mit dem **Bambu Lab CyberBrick Ultimate Kit**, gedruckt auf einem **Bambu Lab P2S**. Als Gehirn dient ein altes **iPhone 6s**.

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
| Vorbild | Land Rover Defender 110 (ab 2020) |
| Maßstab | 1:24. Die Karosse ist so gewählt, dass das iPhone reinpasst. Die Kit-Reifen (gemessen Ø 30 mm) sind ein wenig kleiner als maßstäblich. |
| Maße | 197,8 × 88,0 × 68,4 mm (L × B × H), passt am Stück auf die P2S-Platte |
| Wandstärke | 2 mm, Boden offen ab 13,8 mm über Grund |
| Radhäuser | frei für Kit-Reifen; vorne mit Spiel zum Lenken |
| Datei | [`hardware/stl/karosse_defender110_1-24.stl`](hardware/stl/karosse_defender110_1-24.stl) |

### Schnittstellen in der Karosse

Koordinaten in der STL in mm. X läuft von hinten (0) nach vorne, Y von der rechten zur linken Fahrzeugseite, Z nach oben.

| Was | Anzahl | Position (ca.) | Art |
|---|---|---|---|
| Dach-Magnete | 4 | X 23,6 / 101,6, Y 19,7 / 67,7, Oberkante Z ≈ 77,5 | Tasche Ø 4,4 × 2,3 mm für Magnet 4 × 2 mm, innen verstärkt |
| Leiter | 2 | Heck, linke Fahrzeugseite (von hinten gesehen links), Z ≈ 31 und 59 | Magnettasche Ø 4,4 × 2,3 mm |
| Reserverad-Magnete | 2 | Heck, Mitte ± 11 mm, Z ≈ 47 | Magnettasche Ø 4,4 × 2,3 mm |
| Servo-Welle Spender | 1 | Heck, Mitte, Z ≈ 47 | Durchgang Ø 6,4 mm |
| Kameraloch | 1 | Kühlergrill, von vorne gesehen 18 mm rechts der Mitte, Z ≈ 34 | Durchgang Ø 7,2 mm |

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
| Karosse | `karosse_defender110_1-24.stl` |
| Chassis mit iPhone-Tablett, Servohaltern, Akkuwanne | `chassis.stl` |
| Felgen aus dem Originalmodell (hinten aufs Servo, vorne auf Achsstummel) | `felge_hinten_servo_x2.stl`, `felge_vorne_x2.stl` |
| Achsschenkel vorne (Nachlauf) | `achsschenkel_rechts.stl`, `achsschenkel_links.stl` |
| Reserverad-Spender (Rad, Rückplatte, Rotor, Kupplung, Radkappe, Trichter) | `spender_*.stl` |
| Dachträger mit Reling und Magnetraster | `dachtraeger.stl` |
| Leiter | `leiter.stl` |
| Dachbox mit Deckel | `dachbox.stl`, `dachbox_deckel.stl` |

**Antrieb:** Zwei 360°-Servos aus dem Kit treiben die Hinterräder an. Gelenkt wird über unterschiedliche Drehzahlen, vorne sitzen Nachlaufräder. Das 180°-Servo betreibt den Leckerli-Spender. Alles stammt aus dem Ultimate Kit, nur das iPhone kommt dazu.

Alle Teile sind parametrisch und werden mit `python3 hardware/parts/generate.py` erzeugt. `python3 hardware/parts/assemble.py` setzt alles zusammen und prüft auf Kollisionen.

## Software

| Teil | Was | Doku |
|---|---|---|
| Firmware | MicroPython fürs Core Board: Fernbedienung mit Vorrang, Bluetooth zum iPhone, Spender | [`firmware/README.md`](firmware/README.md) |
| App | Expo/TypeScript fürs iPhone 6s: Mochi-Erkennung mit Apple Vision, Autopilot, Leckerli-Grenzen | [`app/README.md`](app/README.md) |

```
iPhone (App)  ── Bluetooth LE ──►  Core Board im Auto  ◄── CyberBrick-Funk ──  Fernbedienung
 Kamera, Vision, Autopilot           Servos, Spender, LEDs                       hat immer Vorrang
```

## Repo-Aufbau

```
hardware/
  parts/      Generator für alle Teile außer der Karosse (Parameter oben in generate.py)
  stl/        druckfertige Teile
  previews/   Vorschaubilder
  scripts/    Pipeline: 3D-Modell (GLB) → hohle, druckbare Karosse
firmware/     MicroPython fürs CyberBrick Core Board (Bluetooth, Override-Logik)
app/          iPhone-App (Expo, TypeScript): Mochi-Erkennung und Autonomie
docs/         Notizen
```

## Wie die Karosse entstanden ist

Die Vorlage ist ein Render-Modell des Defender 110 mit 1.453 Einzelteilen. So wie es ist, lässt es sich nicht drucken. Die Scripts in `hardware/scripts/` machen daraus eine Druckhülle:

1. Räder und Reserverad abtrennen, alles auf 1:24 skalieren
2. In 0,25-mm-Voxel zerlegen und Lücken bis 1,5 mm schließen
3. Hohl machen mit 2 mm Wand, Boden offen, Unterboden und Radhausreste entfernen
4. Magnettaschen, Servo-Durchgang und Kameraloch einsetzen
5. Zurück in ein Netz wandeln (Marching Cubes) und auf ca. 900.000 Dreiecke vereinfachen

## Hinweis zum Modell

Die Vorlage ist ein frei heruntergeladenes 3D-Modell, die Lizenz ist noch nicht geprüft. Die abgeleitete Karosse ist für den privaten Gebrauch gedacht. Bitte nicht verkaufen oder auf Plattformen wie MakerWorld hochladen, bevor die Lizenz geklärt ist.

## Lizenz

Code (Scripts, Firmware, App) steht unter der [MIT-Lizenz](LICENSE). Die 3D-Daten in `hardware/stl/` und die Vorschaubilder sind davon **ausgenommen**, weil sie von einem fremden Modell mit ungeprüfter Lizenz abgeleitet sind.
