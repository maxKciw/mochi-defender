# Firmware (Core Board im Auto)

MicroPython für das **Multi-Function Core Board auf dem Receiver Shield** im Defender. Die Fernbedienung bleibt unverändert beim Original.

## Was sie macht
- Die Fernbedienung funktioniert wie gewohnt. Wie sie belegt ist, legt die Konfiguration aus der CyberBrick-App fest.
- Zusätzlich läuft Bluetooth LE als „Mochi-Defender“ (Nordic UART). Darüber fährt das iPhone und gibt Leckerlis aus.
- **Die Fernbedienung hat immer Vorrang.** Nach der letzten Eingabe bleibt sie `TIMEOUT_S` Sekunden lang zuständig (Standard 10, in der App einstellbar). Danach darf wieder das iPhone fahren.
- Kommt 0,6 s lang kein Fahrbefehl vom iPhone, bleibt das Auto stehen.
- Das Statuslicht zeigt den Modus: blau = Fernbedienung, grün = Autopilot, gelb = wartet.

## Dateien
| Datei | Zweck |
|---|---|
| `boot.py` | ersetzt das Original-`boot.py`, startet `mochi_main` |
| `app/mochi_main.py` | Hauptprogramm, baut auf `rc_module`, `control` und `parser` des Originals auf |
| `app/mochi_ble.py` | BLE-UART |
| `app/mochi_logic.py` | Vorrang-Logik, Spender, Protokoll. Reines Python, getestet. |
| `tests/test_logic.py` | `python3 -m unittest discover -s firmware/tests` |

## Aufspielen
1. Zuerst das Auto ganz normal mit der CyberBrick-App einrichten und eine Konfiguration aufspielen, dann ist `rc_config` vorhanden. Empfohlene Belegung: linker Stick steuert Servo 1 und 2 im Tank-Modus (360°-Servos), eine Taste schaltet Servo 3 zwischen 45° und 135° (Leckerli).
2. Das Core Board per USB-C anschließen und `mpremote` installieren: `pip install mpremote`.
3. Das Original-`boot.py` sichern: `mpremote fs cp :boot.py boot_original.py`
4. Die Dateien kopieren:
   ```
   mpremote fs cp firmware/app/mochi_main.py :app/mochi_main.py
   mpremote fs cp firmware/app/mochi_ble.py :app/mochi_ble.py
   mpremote fs cp firmware/app/mochi_logic.py :app/mochi_logic.py
   mpremote fs cp firmware/boot.py :boot.py
   mpremote reset
   ```
5. Zurück zum Original: `mpremote fs cp boot_original.py :boot.py`

**Niemals neue Firmware flashen.** Hier werden nur Python-Dateien kopiert. Bambu warnt, dass das Board durch Flashen mit fremden Tools kaputtgeht.

## Noch ungetestet
- Ob das eigene Bluetooth neben dem CyberBrick-Funk stabil läuft. Falls nicht, startet das Auto trotzdem und bleibt per Fernbedienung steuerbar, im Log steht dann „BLE nicht verfuegbar“.
- Die Drehrichtung der Antriebsservos. In der App gibt es eine Testfahrt. Läuft ein Rad falsch herum, in `mochi_main.py` `INVERT_LEFT` bzw. `INVERT_RIGHT` tauschen.
