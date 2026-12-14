# Handover: Mochi Defender App, erster Test-Build aufs iPhone 6s

Stand 14.12.2026, 15:00. Für den Coding Agent. Erster Handover zu diesem Projekt.

## Ziel
Die Expo-App aus `app/` läuft als Development Build auf Max' **altem iPhone 6s (iOS 15)**. Danach verbindet sie sich per Bluetooth mit dem CyberBrick-Auto.

## Quelle der Wahrheit
- Repo: https://github.com/maxKciw/mochi-defender (öffentlich), Stand `3fce6df` auf `main`.
- App: `app/` (Expo SDK 52, RN 0.76.9, TypeScript). Firmware: `firmware/` (MicroPython, CyberBrick Core Board).
- Bei Abweichung gilt das Repo, nicht dieser Text. Kopien der wichtigsten Dateien liegen unter `quellen/`.

## Stand der App
- Wurde **noch nie nativ gebaut**. Bisher geprüft: `npm test` (20 Tests grün), `npm run typecheck` (ohne Fehler). Beides lief in einer Linux-Umgebung ohne Xcode.
- Native Abhängigkeiten, deshalb kein Expo Go: `react-native-vision-camera` 4.6.4 (nutzt `takeSnapshot`), `react-native-ble-plx` 3.5.0, `expo-speech`, `expo-sensors`, `expo-keep-awake`, `expo-dev-client`.
- Lokales Expo-Modul `app/modules/animal-detector` (Swift, Apple Vision `VNRecognizeAnimalsRequest`). JS ruft `requireNativeModule("AnimalDetector").detect(path)` auf. Das Modul wird über den Standardordner `modules/` automatisch verlinkt.
- **Gerade behoben:** Die Swift-Dateien des Moduls lagen bisher nicht im Repo, weil `.gitignore` alle `ios/`-Ordner ausschloss. Jetzt schließt sie nur `app/ios/` und `app/android/` aus. Wer vorher geklont hat: neu pullen.
- `app.json`: Bundle-ID `de.maxwick.mochidefender`, `deploymentTarget` 15.1 über `expo-build-properties`, Texte für Kamera und Bluetooth gesetzt.
- `eas.json` ist neu: Profil `development` (developmentClient, distribution internal, nur Gerät) und `preview`.

## Entscheidungen Max (14.12.2026)
- Das iPhone 6s ist **bei Expo/EAS noch nicht registriert**.
- Welchen Weg er nimmt, ist noch offen (siehe unten). Bundle-ID nicht ändern, ohne Max zu fragen.

## Weg A: EAS Development Build (empfohlen, braucht bezahlten Apple Developer Account)
```
cd app
npm install
npx eas-cli login                 # Max' Expo-Account
npx eas-cli init                  # schreibt extra.eas.projectId in app.json, committen
npx eas-cli device:create         # Link/QR öffnen auf dem iPhone 6s in Safari, Profil installieren
npx eas-cli build -p ios --profile development
```
- Nach `device:create` muss das 6s in der Ad-hoc-Provisioning-Liste stehen. Wurde das Gerät erst nach einem Build registriert: neu bauen (EAS fragt, ob das Profil neu erzeugt werden soll, mit Ja).
- Installation: Link aus dem Build in Safari auf dem 6s öffnen.
- Danach am Mac `npx expo start --dev-client` und im Dev-Client verbinden (gleiches WLAN).
- Apple-Login und Zwei-Faktor-Code gibt Max selbst ein. Keine Zugangsdaten in Dateien oder Commits.

## Weg B: lokal mit Xcode (kostenlose Apple-ID reicht, App läuft dann 7 Tage)
```
cd app
npm install
npx expo run:ios --device         # 6s per Kabel, "Diesem Computer vertrauen"
```
- In Xcode beim Target `MochiDefender` unter Signing ein Team wählen (Personal Team geht).
- Auf dem 6s: Einstellungen → Allgemein → Geräteverwaltung → Entwickler vertrauen.
- Risiko: Ob die installierte Xcode-Version iOS-15-Geräte noch zum Installieren und Debuggen akzeptiert, ist ungeprüft. Wenn nicht: Weg A.

## Bekannte Risiken, beim ersten Build darauf achten
1. **Swift-Modul ungetestet kompiliert.** `AnimalDetectorModule.swift` (38 Zeilen) und `AnimalDetector.podspec` prüfen. Erwartet: `pod install` findet `AnimalDetector`, Build läuft durch.
2. **vision-camera 4.6.4 mit RN 0.76 / New Architecture.** Falls Build-Fehler: `newArchEnabled: false` in `expo-build-properties` (iOS) als erster Versuch, oder Version mit `npx expo install react-native-vision-camera` angleichen.
3. **ble-plx 3.5.0 Config-Plugin** und New Architecture: gleiche Strategie.
4. `npx expo install --check` laufen lassen und Versionen an SDK 52 angleichen. `expo-doctor` meldete im Sandbox-Test nur Netzwerkfehler, sonst nichts.
5. Deployment Target muss 15.1 bleiben (iOS 15 ist das Maximum fürs 6s).

## Akzeptanzkriterien
- App startet auf dem 6s ohne roten Screen. Kamera-Erlaubnis und Bluetooth-Erlaubnis werden abgefragt.
- Kamera-Vorschau läuft. Ein Hundefoto vor der Kamera ergibt im Autopilot-Bereich „links“, „mitte“ oder „rechts“ (der Wert kommt aus `detectAnimals`).
- Ohne Auto: Bluetooth sucht nach „Mochi-Defender“ und stürzt nicht ab.
- Sprachausgabe: Beim Wechsel auf „Mochi gesehen“ spricht die deutsche iOS-Stimme.
- `npm test` und `npm run typecheck` bleiben grün. Fixes einzeln committen und pushen.

## Schnittstelle Auto (nur zur Info, Firmware nicht anfassen)
BLE Nordic UART, Service `6E400001-B5A3-F393-E0A9-E50E24DCCA9E`, Gerätename „Mochi-Defender“.
- App → Auto: `D l r` (Räder −100..100), `T` (Leckerli), `L rrggbb` (LED), `C timeout_s`, `P` (Ping).
- Auto → App: `S MODE treats timeout`, `A T count`.
Details in `quellen/protocol.ts`. Firmware wird nur per `mpremote` kopiert, **nie geflasht**.

## Offen
- Welcher Weg (A oder B) und ob ein bezahlter Apple Developer Account da ist.
- Firmware ist noch nicht aufs Core Board kopiert. Bluetooth-Test mit dem echten Auto folgt danach.
- TTS-Anbindung an Gradium/Phonon ist zurückgestellt. Bis dahin offline `expo-speech`.
