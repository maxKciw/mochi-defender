# Mochi Defender – reine Logik ohne Hardware, laeuft auch auf dem PC (Tests).
#
# Protokoll iPhone -> Auto (eine Zeile pro Befehl):
#   D <links> <rechts>     Fahren, -100..100 (vorwaerts positiv)
#   T                      ein Leckerli ausgeben
#   L <rrggbb>             Statuslicht setzen (hex)
#   C <timeout_s>          Uebernahme-Timeout der Fernbedienung setzen (1..600)
#   P                      Ping
# Auto -> iPhone:
#   S <mode> <treats> <timeout_s>    alle 0,5 s; mode = MANUAL | AUTO | IDLE
#   A T <treats>                     Leckerli ausgegeben

ADC_MID = 2048
ADC_DEADZONE = 250

MODE_MANUAL = "MANUAL"   # Fernbedienung hat die Kontrolle
MODE_AUTO = "AUTO"       # iPhone faehrt
MODE_IDLE = "IDLE"       # niemand faehrt (kein iPhone-Befehl)

DRIVE_FRESH_MS = 600     # so lange gilt ein Fahrbefehl vom iPhone


def remote_active(rc_data, deadzone=ADC_DEADZONE):
    """True, wenn an der Fernbedienung gerade etwas bewegt oder gedrueckt wird.

    rc_data: 10 Werte [L1 L2 L3 R1 R2 R3 K1 K2 K3 K4]; analog 0..4095 (Mitte 2048),
    Tasten 0/1. Alles 0 heisst: keine Fernbedienung verbunden.
    """
    if not rc_data or all(v == 0 for v in rc_data):
        return False
    for v in rc_data[:6]:
        if abs(v - ADC_MID) > deadzone:
            return True
    for v in rc_data[6:10]:
        if v:
            return True
    return False


def clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


class Arbiter:
    """Entscheidet, wer faehrt: Fernbedienung hat immer Vorrang.

    Nach der letzten Eingabe an der Fernbedienung bleibt das Auto timeout_s im
    Modus MANUAL (steht still, wenn nichts gedrueckt wird). Danach darf das iPhone.
    """

    def __init__(self, timeout_s=10):
        self.timeout_ms = int(timeout_s * 1000)
        self.last_remote_ms = None
        self.last_drive_ms = None
        self.drive = (0, 0)

    def set_timeout(self, seconds):
        self.timeout_ms = int(clamp(seconds, 1, 600) * 1000)

    def on_remote(self, rc_data, now_ms):
        if remote_active(rc_data):
            self.last_remote_ms = now_ms

    def on_drive(self, left, right, now_ms):
        self.drive = (clamp(int(left), -100, 100), clamp(int(right), -100, 100))
        self.last_drive_ms = now_ms

    def mode(self, now_ms):
        if self.last_remote_ms is not None and now_ms - self.last_remote_ms < self.timeout_ms:
            return MODE_MANUAL
        if self.last_drive_ms is not None and now_ms - self.last_drive_ms < DRIVE_FRESH_MS:
            return MODE_AUTO
        return MODE_IDLE

    def auto_drive(self, now_ms):
        """Fahrbefehl im AUTO-Modus, sonst (0, 0)."""
        return self.drive if self.mode(now_ms) == MODE_AUTO else (0, 0)


class Dispenser:
    """Pendelt das 180-Grad-Servo zwischen zwei Winkeln; jede Bewegung = 1 Leckerli."""

    def __init__(self, angle_a=45, angle_b=135, min_gap_ms=1500):
        self.angles = (angle_a, angle_b)
        self.pos = 0
        self.count = 0
        self.min_gap_ms = min_gap_ms
        self.last_ms = None

    def rest_angle(self):
        return self.angles[self.pos]

    def trigger(self, now_ms):
        """Gibt den neuen Servowinkel zurueck oder None, wenn zu schnell hintereinander."""
        if self.last_ms is not None and now_ms - self.last_ms < self.min_gap_ms:
            return None
        self.pos = 1 - self.pos
        self.count += 1
        self.last_ms = now_ms
        return self.angles[self.pos]


def parse_line(line):
    """Zerlegt eine Befehlszeile. Gibt (befehl, args) oder None zurueck."""
    parts = line.strip().split()
    if not parts:
        return None
    cmd = parts[0].upper()
    try:
        if cmd == "D" and len(parts) == 3:
            return ("D", (int(float(parts[1])), int(float(parts[2]))))
        if cmd == "T" and len(parts) == 1:
            return ("T", ())
        if cmd == "L" and len(parts) == 2 and len(parts[1]) == 6:
            return ("L", (int(parts[1], 16),))
        if cmd == "C" and len(parts) == 2:
            return ("C", (float(parts[1]),))
        if cmd == "P" and len(parts) == 1:
            return ("P", ())
    except ValueError:
        return None
    return None


def wheel_speeds(left, right, invert_left=False, invert_right=True):
    """Fahrbefehl -> Servo-Geschwindigkeiten. Die Servos sind gespiegelt eingebaut,
    deshalb dreht eine Seite fuer 'vorwaerts' andersherum."""
    l = -left if invert_left else left
    r = -right if invert_right else right
    return clamp(l, -100, 100), clamp(r, -100, 100)
