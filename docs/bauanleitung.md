# Bauanleitung

Alles hier passt zu den STL-Dateien in `hardware/stl/`. Die Maße kommen aus `hardware/parts/generate.py`. Wer etwas ändern will, ändert dort die Parameter oben in der Datei und ruft das Script neu auf.

## 0. Zuerst: Passtest

**Datei:** `00_passtest.stl`, Druckzeit ca. 15 Minuten.

Einige Maße der Kit-Teile sind nur angenommen. Der Passtest prüft sie, bevor die großen Teile gedruckt werden.

| Prüfen | Teil auf dem Passtest | Wenn es nicht passt |
|---|---|---|
| Gummireifen-Sitz | 6 Ringe Ø 29,0 bis 31,5 (links nach rechts) | Den Ring nehmen, auf dem der Reifen stramm sitzt. Seinen Wert als `RIM_SEAT` eintragen (Standard 30,0). Die Felge ist 19 mm breit: an beiden Rändern 2 mm mit Ø 30 für die Flansche des Reifens, dazwischen die Erhöhung `RIM_RIDGE` (Ø 31,0), über die der Reifen schnappt. |
| Servo-Abtrieb | 5 Bohrungen Ø 4,6 bis 5,0 | Die Bohrung nehmen, die sich mit leichtem Druck auf die Servo-Verzahnung schieben lässt, und als `SPLINE_D` eintragen (Standard 4,8). |
| Magnete 4 × 2 mm | 3 Taschen Ø 4,2 / 4,4 / 4,6 | Die Tasche nehmen, in der der Magnet stramm sitzt, und als `MAG_D` eintragen (Standard 4,4). |
| 9g-Servo | Rahmen mit Fenster (23 × 10 mm, Langlöcher) | Das Servo muss durchs Fenster rutschen, die Laschen liegen auf, die Schrauben treffen die Langlöcher. Sonst `SERVO_L`/`SERVO_W` anpassen. |
| iPhone-Klemmen | `01_passtest_iphone_klemme.stl` (eigenes Teil, ca. 10 Min.): Stück Handy-Tablett mit zwei Klemmarmen | iPhone mit Display nach unten einlegen und andrücken. Es soll hörbar einrasten, ohne Wackeln sitzen und sich mit etwas Hebeln wieder lösen. Zu locker: `CLIP_LIP` größer (Standard 0,7) oder `PHONE_CLR` kleiner (Standard 0,3). Zu stramm: umgekehrt. Mit Hülle: `PHONE_W` auf die Breite mit Hülle setzen. |

Danach `python3 hardware/parts/generate.py` laufen lassen. Die STL-Dateien werden dann neu erzeugt.

## 1. Druckteile

Alle Teile in PLA, 0,4-mm-Düse, 0,2 mm Schichthöhe. Wo nichts steht: 3 Wände, 15 % Infill, ohne Stützen.

| Datei | Anzahl | Hinweise |
|---|---|---|
| `karosse_defender90.stl` | 1 | Defender 90 von 1997, in der Mitte verlängert (Standard, `BODY = "defender90"` im Generator). Offener Boden auf die Platte. Baumstützen nur ab Platte (Magnet-Sockel innen, Schnorchel, Radhäuser). Erzeugt von `hardware/scripts/body_d90.py`. |
| `karosse_defender110_1-24.stl` | 1 | Alternative: neuer Defender 110 (`BODY = "defender110"`, dann alle Teile neu erzeugen). |
| `chassis.stl` | 1 | Wie es liegt drucken. Baumstützen unter dem iPhone-Tablett. |
| `felge_hinten_servo_x2.stl` | 2 | Felgenstern nach oben, keine Stützen. |
| `felge_vorne_x2.stl` | 2 | wie oben |
| `achsschenkel_rechts.stl`, `achsschenkel_links.stl` | je 1 | Zum Drucken auf die Seite legen (Achsstummel waagerecht), 100 % Infill. |
| `spender_reserverad.stl` | 1 | Felgenstern nach unten auf die Platte, Stützen nur ab Platte. |
| `spender_rueckplatte.stl` | 1 | Flache Seite nach unten. Der innere Kanal wird überbrückt. |
| `spender_rotor.stl` | 1 | flach |
| `spender_kupplung.stl` | 1 | Stehend, 100 % Infill. |
| `spender_radkappe.stl` | 1 | Mit der Kappe nach unten. |
| `spender_trichter.stl` | 1 | Mit der großen Öffnung nach unten. |
| `dachtraeger.stl` | 1 | Liegt schon richtig herum, die Füße zeigen nach oben. |
| `leiter.stl` | 1 | Auf die Rückseite legen, die Pads zeigen nach oben. |
| `dachbox.stl`, `dachbox_deckel.stl` | je 1 | flach |

**Farben (Vorschlag):** Karosse grün oder grau, Dachträger, Leiter und Reserverad schwarz, Felgen silber. Jedes Teil ist einfarbig, also braucht es keinen Farbwechsel.

## 2. Kaufteile und Kit-Teile

| Teil | Anzahl | Quelle |
|---|---|---|
| Multi-Function Core Board + Receiver Shield | 1 + 1 | Kit |
| 9g-Servo 360° (Dauerdrehung) | 2 | Kit, Antrieb hinten |
| 9g-Servo 180° | 1 | Kit, Leckerli-Spender |
| Gummireifen Ø 30 (gemessen) | 4 | Kit |
| Akku 14500 7,4 V | 1 | Kit |
| Power Switch Modul | 1 | Kit |
| WS2812 LED-Hub + LEDs | 1 + 2–4 | Kit, Scheinwerfer und Statusfarbe |
| Magnete 4 × 2 mm | 16 | Kit (20 enthalten) |
| Schrauben M2,5 × 6 | ca. 10 | Kit |
| Nylonschnur | etwas | Kit, Akku festbinden |
| iPhone 6s | 1 | Schublade |
| Kamera-Verlängerung iPhone 6s (Rückkamera) | 1 | optional, iFixit |

## 3. Zusammenbau

### Magnete
Insgesamt 16 Magnete, immer paarweise. **Vor dem Einkleben die Polung prüfen.** Den Magneten an sein Gegenstück halten, dann einkleben. Sekundenkleber reicht.

| Ort | Karosse | Gegenstück |
|---|---|---|
| Dach | 4 Taschen | 4 Füße am Dachträger |
| Leiter | 2 Taschen am Heck | 2 Pads der Leiter |
| Reserverad | 2 Taschen an der Heckklappe | 2 Abstandshalter der Rückplatte |
| Chassis | 4 Sockel innen an den Schwellern | 4 Säulen am Chassis. Beim Defender 90 mit **Magneten 8 × 4 mm** (8 Stück, nicht aus dem Kit), beim 110 mit Kit-Magneten. |
| Dachträger oben | – | 6 Taschen als Raster für Zubehör, z. B. 2 für die Dachbox |

### Chassis
1. **Antriebsservos (360°):** Von außen durch die Fenster der beiden Halteplatten hinten schieben, der Abtrieb zeigt nach außen. Die Laschen mit den Servo-Schrauben festschrauben.
2. **Hinterräder:** Reifen auf die hinteren Felgen ziehen. Felge auf die Servo-Verzahnung drücken und mit der Servo-Schraube von außen sichern.
3. **Achsschenkel vorne:** Den dicken Zapfen (Ø 6 mm) von oben in die Lagerhülse am vorderen Querbalken stecken, er schaut unten 0,4 mm heraus. Von unten eine gedruckte Scheibe Ø 11 (`scheiben_x4.stl`) auflegen und mit M2,5 × 6 in den Zapfen schrauben. Die Scheibe klemmt am Zapfen, nicht an der Hülse: fest anziehen, der Schenkel dreht trotzdem frei (etwa ±40°) und kann nicht mehr herausfallen. Etwas Fett in die Hülse. Das sind Nachlaufräder wie beim Einkaufswagen, gelenkt wird über die unterschiedliche Drehzahl der Hinterräder.
   **Vorderräder:** Felge auf den Achsstummel (Ø 5 mm) schieben, Scheibe Ø 8 in die Senkung, M2,5 × 6 in den Stummel schrauben.
   **Rückstellung:** Je ein Gummi aus dem Kit vom Zapfen innen am Achsschenkel zum Pfosten in der Mitte des Querbalkens spannen. Die Gummis ziehen die Räder auf Geradeauslauf. Ist ein Gummi zu lang, doppelt nehmen.
4. **Vorderräder:** Reifen auf die vorderen Felgen ziehen, auf die Achsstummel stecken und mit M2,5 × 6 und Scheibe sichern.
5. **Spender-Servo (180°):** Von hinten in den Turm, der Abtrieb zeigt nach hinten.
6. **Akku:** In die Wanne legen und mit der Nylonschnur durch die vier Schlitze festbinden.
7. **Elektronik:** Core Board und Receiver Shield vor dem Akku mit doppelseitigem Klebeband befestigen. Den Power Switch an eine Stelle kleben, die man von unten erreicht.
8. **iPhone:** Mit dem Bildschirm nach unten aufs Tablett legen, das Kamera-Ende nach vorne. Die Rückkamera nach vorne klappen. Gehalten wird das iPhone hinten vom Anschlag, vorne von den zwei Nasen. Zusätzlich ein Gummiband drum.

### Verkabelung (Receiver Shield)
| Port | Gerät |
|---|---|
| Servo 1 | Antrieb rechts (360°) |
| Servo 2 | Antrieb links (360°) |
| Servo 3 | Leckerli-Spender (180°) |
| LED 1 | LED-Hub: Scheinwerfer + Statuslicht |
| Power | Akku über Power Switch |

### Reserverad-Spender
1. Den Rotor von hinten ins Reserverad legen, bis er am Anschlag anliegt.
2. Die Rückplatte einsetzen. Ihre Nase muss im Schlitz unten sitzen, dann zeigt der Auslass nach unten. Einkleben.
3. Die Kupplung auf die Verzahnung des Spender-Servos stecken.
4. Die Karosse aufsetzen und das Reserverad hinten an die Magnete setzen. Die Kupplung greift dabei in den Rotor.
5. Radkappe abziehen und mit einem schmalen Schraubendreher durch die Öffnung die Servo-Schraube durch Rotor und Kupplung ins Servo drehen.
6. Pellets mit dem Trichter einfüllen und die Radkappe wieder einstecken.

**So funktioniert er:** Der Rotor hat 4 Taschen mit Ø 3,8 mm. Das Servo dreht ihn abwechselnd um 90° vor und zurück. Bei jeder Bewegung läuft eine Tasche über den Auslass bei 6 Uhr, und ein Pellet fällt durch den Kanal nach unten raus. In Ruhe liegt keine Tasche über dem Auslass, also rieselt nichts nach. Gedacht ist er für Pellets mit 2 bis 3 mm.

## 4. Was noch offen ist
- Die Kit-Maße (Reifen-Innendurchmesser, Servo, Magnete) sind angenommen. Deshalb zuerst den Passtest drucken.
- Eine Federung gibt es noch nicht. Im Kit sind Federn (0,5 × 5 × 20 und 0,6 × 8 × 20), die lassen sich in einer zweiten Version für die Hinterachse einplanen.
- Die 030-Motoren aus dem Kit sind ungenutzt. Die Servos fahren ruhig und langsam, etwa Schritttempo für einen Dackel. Für mehr Tempo bräuchte es ein gedrucktes Getriebe.
