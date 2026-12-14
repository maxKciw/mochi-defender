# Mochi Defender – WLAN-Zugangspunkt und minimaler WebSocket-Server fuer MicroPython.
#
# Die CyberBrick-Firmware hat kein frei nutzbares Bluetooth (kein Modul `bluetooth`).
# Deshalb spannt das Auto ein eigenes WLAN auf. Das iPhone verbindet sich per
# WebSocket (ws://192.168.4.1/) und schickt dieselben Textzeilen wie im Protokoll
# in mochi_logic.py beschrieben; Status-Zeilen gehen als Text-Frames zurueck.
#
# Die Frame-Funktionen sind reines Python und laufen auch auf dem PC (Tests).
import binascii
import hashlib

try:
    import uasyncio as asyncio
except ImportError:  # PC
    import asyncio

_GUID = b"258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
DEFAULT_SSID = "Mochi-Defender"
WIFI_FILE = "mochi_wifi.json"   # optional auf dem Board: {"ssid": "...", "password": "..."}
MAX_PAYLOAD = 256
OUTBOX_MAX = 8


def accept_key(key):
    """Antwort-Schluessel fuer den WebSocket-Handshake (RFC 6455)."""
    return binascii.b2a_base64(hashlib.sha1(key + _GUID).digest()).strip()


def encode_text(text):
    """Text-Frame vom Server (unmaskiert). Nur kurze Nachrichten (< 126 Bytes)."""
    data = text.encode()
    if len(data) > 125:
        data = data[:125]
    return bytes((0x81, len(data))) + data


def unmask(payload, mask):
    return bytes(b ^ mask[i & 3] for i, b in enumerate(payload))


async def read_frame(reader):
    """Liest einen Frame. Gibt (opcode, payload) zurueck oder None bei Ende/Fehler."""
    head = await reader.readexactly(2)
    opcode = head[0] & 0x0F
    masked = head[1] & 0x80
    n = head[1] & 0x7F
    if n == 126:
        ext = await reader.readexactly(2)
        n = (ext[0] << 8) | ext[1]
    elif n == 127:
        return None
    if n > MAX_PAYLOAD:
        return None
    mask = await reader.readexactly(4) if masked else None
    payload = await reader.readexactly(n) if n else b""
    if mask:
        payload = unmask(payload, mask)
    return opcode, payload


def load_wifi():
    """SSID und Passwort aus mochi_wifi.json, sonst offenes Netz mit Standardnamen."""
    try:
        import ujson
        with open(WIFI_FILE, "r") as f:
            c = ujson.load(f)
        return c.get("ssid") or DEFAULT_SSID, c.get("password") or ""
    except Exception:
        return DEFAULT_SSID, ""


def _activate(ap):
    try:
        ap.active(True)
    except Exception as e:
        print("[MOCHI]AP:", e)


def start_ap():
    """Schaltet den Zugangspunkt ein und gibt die IP-Adresse zurueck.

    Auf dem CyberBrick-Board kehrt ap.active(True) nicht zurueck, sobald rc_module
    das WLAN selbst gestartet hat: der Modus wird gesetzt, aber MicroPython wartet
    endlos auf die Bestaetigung. Deshalb laeuft der Aufruf in einem eigenen Thread,
    und hier wird nur gewartet, bis der Zugangspunkt aktiv ist.
    """
    import network
    import time
    ssid, password = load_wifi()
    ap = network.WLAN(network.AP_IF)
    if not ap.active():
        import _thread
        _thread.start_new_thread(_activate, (ap,))
        for _ in range(50):
            time.sleep_ms(100)
            if ap.active():
                break
    if len(password) >= 8:
        ap.config(essid=ssid, password=password, authmode=network.AUTH_WPA2_PSK)
    else:
        ap.config(essid=ssid, authmode=network.AUTH_OPEN)
    return ap.ifconfig()[0]


class WsLink:
    """Eine WebSocket-Verbindung zum iPhone. Eine neue Verbindung ersetzt die alte."""

    def __init__(self, on_line=None, port=80):
        self._on_line = on_line
        self._port = port
        self._writer = None
        self._outbox = []
        self.ip = None

    @property
    def connected(self):
        return self._writer is not None

    def send(self, text):
        if self._writer is not None and len(self._outbox) < OUTBOX_MAX:
            self._outbox.append(encode_text(text))

    async def serve(self):
        """Startet Zugangspunkt und Server und verschickt wartende Nachrichten."""
        self.ip = start_ap()
        await asyncio.start_server(self._client, "0.0.0.0", self._port)
        print("[MOCHI]WLAN bereit:", self.ip)
        while True:
            await self._flush()
            await asyncio.sleep(0.05)

    async def _flush(self):
        w = self._writer
        if w is None or not self._outbox:
            return
        out, self._outbox = self._outbox, []
        try:
            for frame in out:
                w.write(frame)
            await w.drain()
        except Exception:
            await self._drop(w)

    async def _drop(self, w):
        if self._writer is w:
            self._writer = None
            self._outbox = []
        try:
            w.close()
            await w.wait_closed()
        except Exception:
            pass

    async def _handshake(self, reader, writer):
        key = None
        line = await reader.readline()
        if not line.startswith(b"GET "):
            return False
        while True:
            line = await reader.readline()
            if not line or line == b"\r\n":
                break
            if line.lower().startswith(b"sec-websocket-key:"):
                key = line.split(b":", 1)[1].strip()
        if key is None:
            return False
        writer.write(b"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\n"
                     b"Connection: Upgrade\r\nSec-WebSocket-Accept: " + accept_key(key) + b"\r\n\r\n")
        await writer.drain()
        return True

    async def _client(self, reader, writer):
        try:
            if not await self._handshake(reader, writer):
                writer.close()
                return
            old = self._writer
            self._writer = writer
            self._outbox = []
            if old is not None:
                try:
                    old.close()
                except Exception:
                    pass
            while True:
                frame = await read_frame(reader)
                if frame is None:
                    break
                opcode, payload = frame
                if opcode == 0x8:      # Close
                    break
                if opcode == 0x9:      # Ping -> Pong
                    writer.write(bytes((0x8A, len(payload))) + payload)
                    await writer.drain()
                elif opcode == 0x1 and self._on_line:
                    for line in payload.decode().split("\n"):
                        line = line.strip()
                        if line:
                            try:
                                self._on_line(line)
                            except Exception as e:
                                print("[MOCHI]Zeile:", e)
        except Exception:
            pass
        await self._drop(writer)
