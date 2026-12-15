# Mochi Defender – Hauptprogramm fuer das Fahrzeug-Core-Board.
#
# Baut auf dem originalen CyberBrick-RC-Programm auf (rc_module, control, parser
# bleiben auf dem Board). Unterschied: Zusaetzlich laeuft ein WLAN-WebSocket (mochi_ws), ueber den
# das iPhone faehrt und Leckerlis ausgibt. Die Fernbedienung hat immer Vorrang;
# nach TIMEOUT_S ohne Eingabe darf wieder das iPhone.
#
# Belegung Receiver Shield:
#   Motor 1 = Antrieb rechts, Motor 2 = Antrieb links (030-Motor mit 1:48-Getriebe)
#   Servo 1 = Lenkung (180 Grad), Servo 3 = Leckerli-Spender, LED1 = Hub mit 4 LEDs
#   LED-Index: Bit0 Scheinwerfer rechts, Bit1 Scheinwerfer links, Bit2 Status, Bit3 frei
import sys
import gc
import machine
import uasyncio
import utime
import ujson

sys.path.append("/app")
sys.path.append("/bbl")

import mochi_logic as ml

TIMEOUT_S = 10            # Uebernahme-Timeout der Fernbedienung (per App aenderbar)
MOTOR_RIGHT, MOTOR_LEFT = 1, 2
SERVO_STEER, SERVO_DISPENSER = 1, 3
INVERT_LEFT, INVERT_RIGHT = True, False   # am Auto getestet: rechts laeuft ohne Umkehr vorwaerts, links braucht die Umkehr
STEER_CENTER, STEER_MAX_DEG, STEER_INVERT = 90, 28, False   # Geradeauslauf mit STEER_CENTER trimmen
LED_HEAD, LED_STATUS = 0b0011, 0b0100
COLOR = {ml.MODE_MANUAL: 0x0040FF, ml.MODE_AUTO: 0x00FF40, ml.MODE_IDLE: 0x302000}


def _load_setting(parser):
    try:
        with open("rc_config", "r") as f:
            conf = ujson.load(f)
        s = parser.parse(conf)
        del conf
        gc.collect()
        return s
    except Exception as e:
        print("[MOCHI]rc_config:", e)
        return None


async def run():
    import rc_module
    from control import BBL_Controller
    from parser import DataParser
    from mochi_ws import WsLink

    if rc_module.rc_slave_init() is False:
        print("[MOCHI]rc_slave_init fehlgeschlagen")
        return

    ctrl = BBL_Controller()
    parser = DataParser()
    rc_index = rc_module.rc_index()
    parser.set_slave_idx(rc_index)
    setting = _load_setting(parser)
    ctrl.reinit()

    arb = ml.Arbiter(TIMEOUT_S)
    disp = ml.Dispenser()
    servos = ctrl.servos
    motors = ctrl.motors
    servos.set_angle(SERVO_DISPENSER, disp.rest_angle())
    servos.set_angle(SERVO_STEER, STEER_CENTER)          # Lenkung beim Start in die Mitte
    state = {"mode": None, "status_color": None}

    def on_line(line):
        p = ml.parse_line(line)
        if p is None:
            return
        cmd, args = p
        now = utime.ticks_ms()
        if cmd == "D":
            arb.on_drive(args[0], args[1], now)
        elif cmd == "T":
            ang = disp.trigger(now)
            if ang is not None:
                servos.set_angle(SERVO_DISPENSER, ang)
                link.send("A T %d" % disp.count)
        elif cmd == "L":
            state["status_color"] = args[0]
            ctrl.led1.set_led_effect(0, 1000, 255, LED_STATUS, args[0])
        elif cmd == "C":
            arb.set_timeout(args[0])

    link = WsLink(on_line)

    ctrl.led1.set_led_effect(0, 1000, 255, LED_HEAD, 0xFFFFFF)

    async def control_task():
        nonlocal setting, rc_index
        while True:
            now = utime.ticks_ms()
            if rc_module.file_transfer():
                setting = _load_setting(parser)
                ctrl.reinit()
                ctrl.led1.set_led_effect(0, 1000, 255, LED_HEAD, 0xFFFFFF)
            if rc_index != rc_module.rc_index():
                rc_index = rc_module.rc_index()
                parser.set_slave_idx(rc_index)
                setting = _load_setting(parser)

            rc_data = rc_module.rc_slave_data()
            arb.on_remote(rc_data, now)
            mode = arb.mode(now)

            if mode == ml.MODE_MANUAL:
                if rc_data and setting and not all(v == 0 for v in rc_data):
                    ctrl.handler(setting, rc_index, rc_data)     # Original-Verhalten laut CyberBrick-App
                else:
                    ctrl.stop("BEHAVIOR")
            else:
                l, r = arb.auto_drive(now)
                gas, steer = ml.car_command(l, r)
                ml_l, ml_r = ml.motor_speeds(gas, INVERT_LEFT, INVERT_RIGHT)
                motors.set_speed(MOTOR_LEFT, ml_l)
                motors.set_speed(MOTOR_RIGHT, ml_r)
                if mode == ml.MODE_AUTO:              # im Leerlauf bleibt die Lenkung, wo sie ist
                    ang = ml.steer_angle(steer, STEER_CENTER, STEER_MAX_DEG, STEER_INVERT)
                    if ang != state.get("ang"):
                        state["ang"] = ang
                        print("[MOCHI]lenk", l, r, gas, ang)     # DEBUG
                    servos.set_angle(SERVO_STEER, ang)

            if mode != state["mode"]:
                state["mode"] = mode
                if state["status_color"] is None or mode == ml.MODE_MANUAL:
                    ctrl.led1.set_led_effect(0, 1000, 255, LED_STATUS, COLOR[mode])
            await uasyncio.sleep(0.02)

    async def status_task():
        while True:
            if link.connected:
                link.send("S %s %d %d" % (state["mode"] or ml.MODE_IDLE, disp.count, arb.timeout_ms // 1000))
            await uasyncio.sleep(0.5)

    async def link_task():
        # Faellt das WLAN aus, bleibt das Auto normal fernsteuerbar.
        try:
            await link.serve()
        except Exception as e:
            print("[MOCHI]WLAN nicht verfuegbar:", e)

    await uasyncio.gather(control_task(), status_task(), link_task(), ctrl.executor_handle())


def main():
    try:
        uasyncio.run(run())
    except Exception as e:
        print("[MOCHI]Fehler:", e)
        machine.reset()
