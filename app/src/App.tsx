import React, { useCallback, useEffect, useRef, useState } from "react";
import { Pressable, ScrollView, StyleSheet, Switch, Text, View } from "react-native";
import { StatusBar } from "expo-status-bar";
import { useKeepAwake } from "expo-keep-awake";
import { Accelerometer } from "expo-sensors";
import * as Speech from "expo-speech";
import { Camera, useCameraDevice, useCameraPermission } from "react-native-vision-camera";
import { detectAnimals } from "../modules/animal-detector";

import { Car, ConnState } from "./car";
import { CarMode, driveCmd, lightCmd, timeoutCmd, treatCmd } from "./protocol";
import { AutoState, initialAuto, Phase, step } from "./autonomy";
import { bestDog, Rotation, Target } from "./vision";
import { initialLimiter, LimiterState, msUntilAllowed, recordTreat } from "./treatLimiter";
import { eventForTransition, initialVoice, pickPhrase, VoiceState } from "./voice";
import { DEFAULT_SETTINGS, loadLimiter, loadSettings, saveLimiter, saveSettings, Settings } from "./settings";

const TICK_MS = 100;
const TARGET_STALE_MS = 700;

const PHASE_TEXT: Record<Phase, string> = {
  AUS: "Autopilot aus", PAUSE_FERNBEDIENUNG: "Fernbedienung hat übernommen", SUCHEN: "Sucht Mochi …",
  SCHAUEN: "Schaut sich um …", ANFAHRT: "Fährt zu Mochi", VERLOREN: "Mochi aus den Augen verloren",
  BELOHNUNG: "Leckerli!", RUECKZUG: "Macht Platz", WARTEN: "Wartet, bis wieder ein Leckerli erlaubt ist",
  AUSWEICHEN: "Angestoßen, weicht aus", RUHE: "Macht Pause",
};

export default function App() {
  useKeepAwake();
  const [conn, setConn] = useState<ConnState>("aus");
  const [carMode, setCarMode] = useState<CarMode | null>(null);
  const [enabled, setEnabled] = useState(false);
  const [settings, setSettings] = useState<Settings>(DEFAULT_SETTINGS);
  const [phase, setPhase] = useState<Phase>("AUS");
  const [target, setTarget] = useState<Target | null>(null);
  const [limiter, setLimiter] = useState<LimiterState>(() => initialLimiter(Date.now()));
  const [lastSeenText, setLastSeenText] = useState("–");

  const car = useRef<Car | null>(null);
  const camera = useRef<Camera>(null);
  const autoRef = useRef<AutoState>(initialAuto(Date.now()));
  const targetRef = useRef<{ t: Target | null; at: number }>({ t: null, at: 0 });
  const bumpAt = useRef(0);
  const lastColor = useRef<number | null>(null);
  const manualDrive = useRef<[number, number] | null>(null);
  const phaseRef = useRef<Phase>("AUS");
  const voiceRef = useRef<VoiceState>(initialVoice());
  const live = useRef({ enabled, carMode, settings, limiter });
  live.current = { enabled, carMode, settings, limiter };

  const { hasPermission, requestPermission } = useCameraPermission();
  const device = useCameraDevice("back");

  // Einstellungen und Zähler laden
  useEffect(() => {
    loadSettings().then(setSettings);
    loadLimiter().then((l) => l && setLimiter(l));
    if (!hasPermission) requestPermission();
  }, []);

  // WLAN-Verbindung zum Auto
  useEffect(() => {
    const c = new Car(setConn, (m) => {
      if (m.type === "status") setCarMode(m.mode);
    });
    car.current = c;
    c.start();
    return () => c.stop();
  }, []);

  // Timeout der Fernbedienung ans Auto schicken
  useEffect(() => {
    if (conn === "verbunden") car.current?.send(timeoutCmd(settings.overrideTimeoutS));
  }, [conn, settings.overrideTimeoutS]);

  // Stoss-Erkennung über den Beschleunigungssensor
  useEffect(() => {
    Accelerometer.setUpdateInterval(50);
    const sub = Accelerometer.addListener(({ x, y, z }) => {
      const g = Math.sqrt(x * x + y * y + z * z);
      if (Math.abs(g - 1) > live.current.settings.bumpG) bumpAt.current = Date.now();
    });
    return () => sub.remove();
  }, []);

  // Mochi-Erkennung: Schnappschuss -> Apple Vision, so schnell das iPhone kann
  useEffect(() => {
    let running = true;
    (async () => {
      while (running) {
        const cam = camera.current;
        if (!live.current.enabled || !cam) { await sleep(300); continue; }
        try {
          const snap = await cam.takeSnapshot({ quality: 60 });
          const dets = await detectAnimals(snap.path);
          const s = live.current.settings;
          const t = bestDog(dets, s.rotation, s.mirror);
          targetRef.current = { t, at: Date.now() };
          setTarget(t);
          if (t) setLastSeenText(new Date().toLocaleTimeString("de-DE"));
        } catch {
          await sleep(500);
        }
      }
    })();
    return () => { running = false; };
  }, []);

  const giveTreat = useCallback((now = Date.now()) => {
    car.current?.send(treatCmd());
    setLimiter((l) => { const n = recordTreat(l, now); saveLimiter(n); return n; });
  }, []);

  // Steuerschleife
  useEffect(() => {
    const id = setInterval(() => {
      const now = Date.now();
      const { enabled: en, carMode: cm, settings: s, limiter: lim } = live.current;
      const c = car.current;
      if (!c?.connected) return;

      if (manualDrive.current) { c.send(driveCmd(...manualDrive.current)); return; }

      const tr = targetRef.current;
      const t = now - tr.at < TARGET_STALE_MS ? tr.t : null;
      const allowedIn = msUntilAllowed(lim, s, now);
      const [next, out] = step(autoRef.current, {
        now, enabled: en, carMode: cm, target: t, bump: now - bumpAt.current < 250,
        treatAllowedInMs: Number.isFinite(allowedIn) ? allowedIn : 24 * 3600_000,
      });
      autoRef.current = next;
      if (next.phase !== phaseRef.current) {
        const ev = eventForTransition(phaseRef.current, next.phase);
        phaseRef.current = next.phase;
        setPhase(next.phase);
        if (ev && s.voice) {
          const [vs, phrase] = pickPhrase(voiceRef.current, ev, now);
          voiceRef.current = vs;
          if (phrase) Speech.speak(phrase, { language: "de-DE", rate: 1.0, pitch: 1.1 });
        }
      }
      if (out.drive) c.send(driveCmd(out.drive[0], out.drive[1]));
      if (out.treat) giveTreat(now);
      if (en && out.color !== lastColor.current) { lastColor.current = out.color; c.send(lightCmd(out.color)); }
    }, TICK_MS);
    return () => clearInterval(id);
  }, [giveTreat]);

  const update = (patch: Partial<Settings>) => {
    setSettings((s) => { const n = { ...s, ...patch }; saveSettings(n); return n; });
  };

  const allowedIn = msUntilAllowed(limiter, settings, Date.now());
  const nextText = allowedIn === 0 ? "jetzt" : Number.isFinite(allowedIn) ? `in ${Math.ceil(allowedIn / 60000)} min` : "morgen";

  return (
    <View style={st.root}>
      <StatusBar style="light" />
      <ScrollView contentContainerStyle={st.scroll}>
        <Text style={st.title}>Mochi Defender</Text>

        <View style={st.row}>
          <Badge label="WLAN Mochi-Defender" value={conn} ok={conn === "verbunden"} />
          <Badge label="Auto" value={carMode ?? "–"} ok={carMode === "AUTO"} />
        </View>

        <View style={st.card}>
          <View style={st.between}>
            <Text style={st.h2}>Autopilot</Text>
            <Switch value={enabled} onValueChange={setEnabled} />
          </View>
          <Text style={st.big}>{PHASE_TEXT[phase]}</Text>
          <Text style={st.muted}>
            {target ? `Mochi gesehen: ${target.cx < 0.4 ? "links" : target.cx > 0.6 ? "rechts" : "mittig"}, Größe ${(target.size * 100).toFixed(0)} %` : "Kein Mochi im Bild"}
            {"  ·  "}zuletzt {lastSeenText}
          </Text>
        </View>

        <View style={st.cameraBox}>
          {device && hasPermission ? (
            <Camera ref={camera} style={StyleSheet.absoluteFill} device={device} isActive video photo={false} />
          ) : (
            <Text style={st.muted}>Kamera nicht verfügbar</Text>
          )}
        </View>

        <View style={st.card}>
          <Text style={st.h2}>Leckerlis</Text>
          <Text style={st.big}>{limiter.countToday} / {settings.maxPerDay} heute · nächstes {nextText}</Text>
          <Pressable style={st.button} onPress={() => giveTreat()}>
            <Text style={st.buttonText}>Leckerli jetzt geben</Text>
          </Pressable>
        </View>

        <View style={st.card}>
          <Text style={st.h2}>Testfahrt (gedrückt halten)</Text>
          <View style={st.pad}>
            <Hold label="▲" onHold={(on) => (manualDrive.current = on ? [35, 35] : null)} />
            <View style={st.row}>
              <Hold label="◀" onHold={(on) => (manualDrive.current = on ? [-25, 25] : null)} />
              <Hold label="▼" onHold={(on) => (manualDrive.current = on ? [-35, -35] : null)} />
              <Hold label="▶" onHold={(on) => (manualDrive.current = on ? [25, -25] : null)} />
            </View>
          </View>
          <Text style={st.muted}>Fährt ein Rad falsch herum, in firmware/app/mochi_main.py INVERT_LEFT bzw. INVERT_RIGHT tauschen.</Text>
        </View>

        <View style={st.card}>
          <Text style={st.h2}>Einstellungen</Text>
          <Stepper label="Minuten zwischen Leckerlis" value={settings.minIntervalMin} step={5} min={1} max={240} onChange={(v) => update({ minIntervalMin: v })} />
          <Stepper label="Leckerlis pro Tag" value={settings.maxPerDay} step={1} min={1} max={50} onChange={(v) => update({ maxPerDay: v })} />
          <Stepper label="Fernbedienung hat Vorrang (s)" value={settings.overrideTimeoutS} step={5} min={5} max={600} onChange={(v) => update({ overrideTimeoutS: v })} />
          <Stepper label="Stoss-Empfindlichkeit (g)" value={settings.bumpG} step={0.1} min={0.2} max={2} onChange={(v) => update({ bumpG: Math.round(v * 10) / 10 })} />
          <View style={st.between}>
            <Text style={st.label}>Sprachausgabe</Text>
            <Switch value={settings.voice} onValueChange={(v) => update({ voice: v })} />
          </View>
          <View style={st.between}>
            <Text style={st.label}>Kamera-Drehung</Text>
            <Pressable onPress={() => update({ rotation: (((settings.rotation + 90) % 360) as Rotation) })}>
              <Text style={st.link}>{settings.rotation}°</Text>
            </Pressable>
          </View>
          <View style={st.between}>
            <Text style={st.label}>Kamerabild spiegeln</Text>
            <Switch value={settings.mirror} onValueChange={(v) => update({ mirror: v })} />
          </View>
          <Text style={st.muted}>Kalibrieren: Mochi links vor das Auto setzen. Oben muss „links“ stehen. Sonst Drehung oder Spiegeln ändern.</Text>
        </View>
      </ScrollView>
    </View>
  );
}

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

function Badge({ label, value, ok }: { label: string; value: string; ok: boolean }) {
  return (
    <View style={[st.badge, ok && st.badgeOk]}>
      <Text style={st.muted}>{label}</Text>
      <Text style={st.badgeText}>{value}</Text>
    </View>
  );
}

function Hold({ label, onHold }: { label: string; onHold: (on: boolean) => void }) {
  return (
    <Pressable style={st.padBtn} onPressIn={() => onHold(true)} onPressOut={() => onHold(false)}>
      <Text style={st.buttonText}>{label}</Text>
    </Pressable>
  );
}

function Stepper(p: { label: string; value: number; step: number; min: number; max: number; onChange: (v: number) => void }) {
  const set = (v: number) => p.onChange(Math.min(p.max, Math.max(p.min, v)));
  return (
    <View style={st.between}>
      <Text style={st.label}>{p.label}</Text>
      <View style={st.row}>
        <Pressable onPress={() => set(p.value - p.step)}><Text style={st.link}>−</Text></Pressable>
        <Text style={st.value}>{p.value}</Text>
        <Pressable onPress={() => set(p.value + p.step)}><Text style={st.link}>+</Text></Pressable>
      </View>
    </View>
  );
}

const st = StyleSheet.create({
  root: { flex: 1, backgroundColor: "#11140f" },
  scroll: { padding: 16, paddingTop: 56, gap: 12 },
  title: { color: "#e9eadf", fontSize: 26, fontWeight: "700" },
  h2: { color: "#e9eadf", fontSize: 17, fontWeight: "600" },
  big: { color: "#e9eadf", fontSize: 16, marginTop: 6 },
  label: { color: "#c9cbbd", fontSize: 15, flexShrink: 1 },
  muted: { color: "#8b8f7d", fontSize: 13, marginTop: 4 },
  value: { color: "#e9eadf", fontSize: 16, minWidth: 44, textAlign: "center" },
  link: { color: "#b5c97a", fontSize: 22, paddingHorizontal: 10 },
  card: { backgroundColor: "#1c2118", borderRadius: 14, padding: 14, gap: 8 },
  row: { flexDirection: "row", gap: 10, alignItems: "center" },
  between: { flexDirection: "row", justifyContent: "space-between", alignItems: "center" },
  badge: { flex: 1, backgroundColor: "#1c2118", borderRadius: 12, padding: 10 },
  badgeOk: { borderWidth: 1, borderColor: "#7f9b4a" },
  badgeText: { color: "#e9eadf", fontSize: 16, fontWeight: "600" },
  cameraBox: { height: 180, borderRadius: 14, overflow: "hidden", backgroundColor: "#000", alignItems: "center", justifyContent: "center" },
  button: { backgroundColor: "#7f9b4a", borderRadius: 12, padding: 14, alignItems: "center" },
  buttonText: { color: "#11140f", fontSize: 17, fontWeight: "700" },
  pad: { alignItems: "center", gap: 10 },
  padBtn: { backgroundColor: "#b5c97a", borderRadius: 12, width: 64, height: 52, alignItems: "center", justifyContent: "center" },
});
