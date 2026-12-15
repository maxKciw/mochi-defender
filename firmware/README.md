# Firmware (Core Board im Auto)

MicroPython für das **Multi-Function Core Board auf dem Receiver Shield** im Defender. Die Fernbedienung bleibt unverändert beim Original.

## Was sie macht
- Die Fernbedienung funktioniert wie gewohnt. Wie sie belegt ist, legt die Konfiguration aus der CyberBrick-App fest.
- Zusätzlich spannt das Auto das WLAN „Mochi-Defender“ auf (192.168.4.1). Das iPhone verbindet sich per WebSocket, fährt darüber und gibt Leckerlis aus. Bluetooth geht nicht: Die CyberBrick-Firmware hat kein Modul `bluetooth`.
- **Die Fernbedienung hat immer Vorrang.** Nach der letzten Eingabe bleibt sie `TIMEOUT_S` Sekunden lang zuständig (Standard 10, in der App einstellbar). Danach darf wieder das iPhone fahren.
- Kommt 0,6 s lang kein Fahrbefehl vom iPhone, bleibt das Auto stehen.
- Das Statuslicht zeigt den Modus: blau = Fernbedienung, grün = Autopilot, gelb = wartet.

## Dateien
| Datei | Zweck |
|---|---|
| `boot.py` | ersetzt das Original-`boot.py`, startet `mochi_main` |
| `app/mochi_main.py` | Hauptprogramm, baut auf `rc_module`, `control` und `parser` des Originals auf |
| `app/mochi_ws.py` | WLAN-Zugangspunkt und WebSocket-Server |
| `app/mochi_logic.py` | Vorrang-Logik, Spender, Protokoll. Reines Python, getestet. |
| `tests/test_logic.py` | `python3 -m unittest discover -s firmware/tests` |

## Aufspielen
1. Zuerst das Auto ganz normal mit der CyberBrick-App einrichten und eine Konfiguration aufspielen, dann ist `rc_config` vorhanden. Empfohlene Belegung: ein Stick gibt Gas auf Motor 1 und 2 (Motor 1 umgekehrt, die Motoren sind gespiegelt eingebaut), der andere lenkt mit Servo 1 (180°), eine Taste schaltet Servo 3 zwischen 45° und 135° (Leckerli).
2. Das Core Board per USB-C anschließen und `mpremote` installieren: `pip install mpremote`.
3. Das Original-`boot.py` sichern: `mpremote resume fs cp :boot.py boot_original.py`
   Immer mit `resume` arbeiten: Ohne startet mpremote das CyberBrick-Programm per Soft-Reset neu und kommt nicht in die Konsole.
4. Die Dateien kopieren:
   ```
   mpremote resume fs cp firmware/app/mochi_main.py :app/mochi_main.py
   mpremote resume fs cp firmware/app/mochi_ws.py :app/mochi_ws.py
   mpremote resume fs cp firmware/app/mochi_logic.py :app/mochi_logic.py
   mpremote resume fs cp firmware/boot.py :boot.py
   mpremote resume reset
   ```
5. Zurück zum Original: `mpremote resume fs cp boot_original.py :boot.py`
6. Optional ein WLAN-Passwort setzen: Datei `mochi_wifi.json` mit `{"ssid": "Mochi-Defender", "password": "mindestens8zeichen"}` aufs Board kopieren. Ohne die Datei ist das WLAN offen.

**Niemals neue Firmware flashen.** Hier werden nur Python-Dateien kopiert. Bambu warnt, dass das Board durch Flashen mit fremden Tools kaputtgeht.

## Noch ungetestet
- Ob das WLAN neben dem CyberBrick-Funk der Fernbedienung stabil läuft. Der Start auf dem Board ist geprüft (WLAN sichtbar, WebSocket-Selbsttest bestanden), die Fernbedienung parallel dazu noch nicht.
- Antrieb und Lenkung am echten Auto. Anschluss: Motor 1 = rechts, Motor 2 = links, Servo 1 = Lenkung, Servo 3 = Spender. Läuft ein Rad falsch herum, in `mochi_main.py` `INVERT_LEFT` bzw. `INVERT_RIGHT` tauschen. Lenkt er falsch herum: `STEER_INVERT`. Zieht er zur Seite: `STEER_CENTER` um ein paar Grad ändern.
- Das iPhone schickt weiter Werte für links und rechts. Die Firmware macht daraus Gas und Lenkeinschlag (`car_command`). Auf der Stelle drehen geht nicht mehr: Daraus wird eine enge Kurve vorwärts.
