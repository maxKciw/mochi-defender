// Spricht einen Spruch: zuerst die vorab erzeugte Gradium-Aufnahme (Phonon, liegt in der App,
// braucht kein Netz), sonst die iOS-Stimme. Die Aufnahmen erzeugt tools/voice/generate.mjs.

import * as Speech from "expo-speech";
import { CLIPS } from "./voiceClips";

type Sound = { unloadAsync: () => Promise<unknown> };

let Av: typeof import("expo-av") | null = null;
try {
  Av = require("expo-av");
} catch {
  Av = null; // Build ohne Audio-Modul
}

let current: Sound | null = null;
let modeSet = false;

function speakWithIos(phrase: string) {
  Speech.speak(phrase, { language: "de-DE", rate: 1.0, pitch: 1.1 });
}

export async function say(phrase: string): Promise<"gradium" | "ios"> {
  const clip = CLIPS[phrase];
  if (clip !== undefined && Av) {
    try {
      if (!modeSet) {
        await Av.Audio.setAudioModeAsync({ playsInSilentModeIOS: true });
        modeSet = true;
      }
      const previous = current;
      current = null;
      previous?.unloadAsync().catch(() => {});
      Speech.stop();
      const { sound } = await Av.Audio.Sound.createAsync(clip, { shouldPlay: true });
      current = sound;
      sound.setOnPlaybackStatusUpdate((status) => {
        if (status.isLoaded && status.didJustFinish) {
          if (current === sound) current = null;
          sound.unloadAsync().catch(() => {});
        }
      });
      return "gradium";
    } catch {
      // weiter mit der iOS-Stimme
    }
  }
  speakWithIos(phrase);
  return "ios";
}
