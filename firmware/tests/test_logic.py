import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))
import mochi_logic as ml

NEUTRAL = [2048] * 6 + [0] * 4


class RemoteTest(unittest.TestCase):
    def test_no_remote(self):
        self.assertFalse(ml.remote_active([0] * 10))
        self.assertFalse(ml.remote_active(None))

    def test_neutral_and_deadzone(self):
        self.assertFalse(ml.remote_active(NEUTRAL))
        self.assertFalse(ml.remote_active([2048 + 200] + NEUTRAL[1:]))

    def test_stick_and_button(self):
        self.assertTrue(ml.remote_active([3500] + NEUTRAL[1:]))
        self.assertTrue(ml.remote_active(NEUTRAL[:6] + [0, 1, 0, 0]))


class ArbiterTest(unittest.TestCase):
    def test_remote_overrides_and_times_out(self):
        a = ml.Arbiter(timeout_s=10)
        a.on_drive(50, 50, 0)
        self.assertEqual(a.mode(100), ml.MODE_AUTO)
        a.on_remote([4000] + NEUTRAL[1:], 200)
        a.on_drive(50, 50, 300)
        self.assertEqual(a.mode(300), ml.MODE_MANUAL)
        self.assertEqual(a.auto_drive(300), (0, 0))
        a.on_remote(NEUTRAL, 5000)              # losgelassen, Timer laeuft weiter
        a.on_drive(40, 40, 10150)
        self.assertEqual(a.mode(10150), ml.MODE_MANUAL)
        a.on_drive(40, 40, 10300)
        self.assertEqual(a.mode(10300), ml.MODE_AUTO)
        self.assertEqual(a.auto_drive(10300), (40, 40))

    def test_stale_drive_command_stops(self):
        a = ml.Arbiter()
        a.on_drive(80, 80, 0)
        self.assertEqual(a.mode(ml.DRIVE_FRESH_MS + 1), ml.MODE_IDLE)
        self.assertEqual(a.auto_drive(ml.DRIVE_FRESH_MS + 1), (0, 0))

    def test_clamps(self):
        a = ml.Arbiter()
        a.on_drive(500, -500, 0)
        self.assertEqual(a.drive, (100, -100))
        a.set_timeout(5000)
        self.assertEqual(a.timeout_ms, 600000)


class DispenserTest(unittest.TestCase):
    def test_alternates_and_rate_limits(self):
        d = ml.Dispenser(45, 135, min_gap_ms=1500)
        self.assertEqual(d.rest_angle(), 45)
        self.assertEqual(d.trigger(0), 135)
        self.assertIsNone(d.trigger(1000))
        self.assertEqual(d.trigger(1600), 45)
        self.assertEqual(d.count, 2)


class ParseTest(unittest.TestCase):
    def test_commands(self):
        self.assertEqual(ml.parse_line("D 30 -20"), ("D", (30, -20)))
        self.assertEqual(ml.parse_line("t"), ("T", ()))
        self.assertEqual(ml.parse_line("L 00ff40"), ("L", (0x00FF40,)))
        self.assertEqual(ml.parse_line("C 15"), ("C", (15.0,)))
        self.assertIsNone(ml.parse_line("D 1"))
        self.assertIsNone(ml.parse_line("X"))
        self.assertIsNone(ml.parse_line("L zzzzzz"))

    def test_geradeaus_und_rueckwaerts(self):
        self.assertEqual(ml.car_command(50, 50), (50, 0))
        self.assertEqual(ml.car_command(-40, -40), (-40, 0))
        self.assertEqual(ml.car_command(0, 0), (0, 0))

    def test_kurve(self):
        gas, steer = ml.car_command(60, 20)
        self.assertEqual((gas, steer), (40, 50))          # links schneller = nach rechts
        self.assertEqual(ml.car_command(20, 60), (40, -50))

    def test_drehen_auf_der_stelle_wird_enge_kurve(self):
        self.assertEqual(ml.car_command(50, -50), (30, 100))
        self.assertEqual(ml.car_command(-50, 50), (30, -100))

    def test_lenkwinkel(self):
        self.assertEqual(ml.steer_angle(0), 90)
        self.assertEqual(ml.steer_angle(100), 118)
        self.assertEqual(ml.steer_angle(-100), 62)
        self.assertEqual(ml.steer_angle(100, invert=True), 62)
        self.assertEqual(ml.steer_angle(50, center=93), 107)

    def test_motoren(self):
        self.assertEqual(ml.motor_speeds(50), (1024, -1024))
        self.assertEqual(ml.motor_speeds(-100, True, False), (2048, -2048))
        self.assertEqual(ml.motor_speeds(300), (2048, -2048))


if __name__ == "__main__":
    unittest.main()
