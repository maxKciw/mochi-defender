# iPhone-App

Expo (SDK 52) mit TypeScript, läuft auf dem **iPhone 6s mit iOS 15**. Das iPhone liegt mit dem Bildschirm nach unten im Defender. Es erkennt Mochi mit der Kamera und fährt das Auto über dessen WLAN (WebSocket).

## Funktionen
- **Mochi-Erkennung** mit Apple Vision (`VNRecognizeAnimalsRequest`, erkennt Hunde und Katzen), lokal auf dem Gerät, ohne Internet. Das übernimmt das kleine native Modul in `modules/animal-detector`.
- **Autopilot** (`src/autonomy.ts`): Er sucht durch Drehen auf der Stelle, fährt zu Mochi und lenkt dabei zur Bildmitte. Ist er nah genug, gibt es ein Leckerli, danach weicht er zurück und wartet. Ohne Abstandssensor fährt er nur geradeaus, wenn er Mochi sieht.
- **Stoß-Erkennung** über den Beschleunigungssensor: Bei einem Stoß setzt er zurück und dreht in die andere Richtung.
- **Leckerli-Grenzen:** Mindestabstand (Standard 20 min) und Tageshöchstmenge (Standard 8).
- **Sprachausgabe:** Er spricht offline mit der deutschen iOS-Stimme und hat zufällig gemischte Sprüche für „Mochi gesehen“, „Leckerli“, „Mochi weg“, „angestoßen“, „Fernbedienung übernimmt“ und „Pause“. Damit es nicht nervt, wartet er zwischen gleichen Sprüchen. Die Sprüche stehen in `src/voice.ts` und lassen sich dort leicht anpassen. In den Einstellungen abschaltbar.
- **Testfahrt und Kalibrierung** für Raddrehrichtung und Kamera-Drehung.

## Bauen und aufs iPhone bringen
Du brauchst einen Mac mit Xcode. Eine kostenlose Apple-ID reicht, die App muss dann alle 7 Tage neu installiert werden.

```
cd app
npm install
npx expo run:ios --device      # iPhone per Kabel anschließen
```

`expo run:ios` erzeugt das iOS-Projekt, bindet das native Modul ein und installiert einen Development Build.

## Tests
```
npm test          # Autopilot, Protokoll, Vision-Umrechnung, Leckerli-Grenzen
npm run typecheck
```

## Erste Inbetriebnahme
1. Das Auto einschalten und das iPhone mit dem WLAN „Mochi-Defender“ verbinden. In der App muss „WLAN Mochi-Defender“ auf „verbunden“ springen.
2. **Testfahrt:** ▲ gedrückt halten. Fahren beide Räder vorwärts? Sonst die Firmware anpassen (siehe `firmware/README.md`).
3. **Kamera kalibrieren:** Mochi oder ein Hundefoto links vors Auto halten. Unter „Autopilot“ muss „links“ stehen. Sonst Kamera-Drehung oder Spiegeln ändern.
4. Leckerli-Taste testen.
5. Autopilot einschalten, das iPhone mit dem Bildschirm nach unten einlegen, die Karosse drauf.

## Stimme (Gradium Phonon)

Die Sprüche aus `src/voice.ts` liegen als fertige Aufnahmen in `assets/voice` und werden ohne Netz abgespielt
(`src/speaker.ts`). Fehlt eine Aufnahme oder das Audio-Modul im Build, spricht die iOS-Stimme.
Erzeugt werden sie lokal mit Gradiums offenem Modell Phonon (`gradium/phonon-40m-de`, CC BY-NC 4.0, nur
nicht-kommerziell), ohne Cloud und ohne API-Key. Nach jeder Textänderung neu erzeugen:

```bash
tools/voice/build-pack.sh <paket-ordner> <ordner-mit-modelldateien>   # einmalig
node --experimental-strip-types tools/voice/generate.mjs <paket-ordner>
```

Der Name wird als „Motschi“ an die Stimme gegeben, damit sie ihn richtig ausspricht. Braucht macOS mit Google Chrome.
