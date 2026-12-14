# Mochi Defender – minimaler BLE-UART (Nordic UART Service) fuer MicroPython.
# Das iPhone verbindet sich als Central, schreibt Textzeilen auf RX und
# bekommt Status-Zeilen per Notify auf TX.
import bluetooth
from micropython import const

_IRQ_CENTRAL_CONNECT = const(1)
_IRQ_CENTRAL_DISCONNECT = const(2)
_IRQ_GATTS_WRITE = const(3)

_FLAG_WRITE = const(0x0008)
_FLAG_WRITE_NO_RESPONSE = const(0x0004)
_FLAG_NOTIFY = const(0x0010)

_UART_UUID = bluetooth.UUID("6E400001-B5A3-F393-E0A9-E50E24DCCA9E")
_UART_TX = (bluetooth.UUID("6E400003-B5A3-F393-E0A9-E50E24DCCA9E"), _FLAG_NOTIFY)
_UART_RX = (bluetooth.UUID("6E400002-B5A3-F393-E0A9-E50E24DCCA9E"), _FLAG_WRITE | _FLAG_WRITE_NO_RESPONSE)
_UART_SERVICE = (_UART_UUID, (_UART_TX, _UART_RX))


def _adv_payload(name):
    payload = bytearray()

    def _append(adv_type, value):
        payload.extend(bytes((len(value) + 1, adv_type)) + value)

    _append(0x01, b"\x06")                       # Flags: general discoverable, no BR/EDR
    _append(0x09, name.encode())                 # vollstaendiger Name
    return payload


class BleUart:
    def __init__(self, name="Mochi-Defender", on_line=None):
        self._ble = bluetooth.BLE()
        self._ble.active(True)
        self._ble.irq(self._irq)
        ((self._tx, self._rx),) = self._ble.gatts_register_services((_UART_SERVICE,))
        self._ble.gatts_set_buffer(self._rx, 128, True)
        self._conns = set()
        self._buf = b""
        self._on_line = on_line
        self._payload = _adv_payload(name)
        self._advertise()

    @property
    def connected(self):
        return len(self._conns) > 0

    def _advertise(self):
        self._ble.gap_advertise(200_000, adv_data=self._payload)

    def _irq(self, event, data):
        if event == _IRQ_CENTRAL_CONNECT:
            conn, _, _ = data
            self._conns.add(conn)
        elif event == _IRQ_CENTRAL_DISCONNECT:
            conn, _, _ = data
            self._conns.discard(conn)
            self._advertise()
        elif event == _IRQ_GATTS_WRITE:
            _, handle = data
            if handle == self._rx:
                self._buf += self._ble.gatts_read(self._rx)
                while b"\n" in self._buf:
                    line, self._buf = self._buf.split(b"\n", 1)
                    if self._on_line:
                        try:
                            self._on_line(line.decode().strip())
                        except Exception as e:
                            print("[MOCHI]BLE line error:", e)
                if len(self._buf) > 256:
                    self._buf = b""

    def send(self, text):
        data = (text + "\n").encode()
        for conn in self._conns:
            try:
                self._ble.gatts_notify(conn, self._tx, data)
            except Exception:
                pass
