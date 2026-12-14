// Bluetooth-Verbindung zum Defender (react-native-ble-plx).
import { BleManager, Device, Subscription } from "react-native-ble-plx";
import {
  CarMessage, DEVICE_NAME, fromBase64, LineBuffer, parseCarLine, toBase64, UART_RX, UART_SERVICE, UART_TX,
} from "./protocol";

export type ConnState = "aus" | "suche" | "verbinde" | "verbunden";

export class Car {
  private manager = new BleManager();
  private device: Device | null = null;
  private sub: Subscription | null = null;
  private lines = new LineBuffer();
  private stopped = false;
  private queue: Promise<unknown> = Promise.resolve();

  constructor(
    private onState: (s: ConnState) => void,
    private onMessage: (m: CarMessage) => void,
  ) {}

  start() {
    this.stopped = false;
    const ready = this.manager.onStateChange((st) => {
      if (st === "PoweredOn") { ready.remove(); this.scan(); }
    }, true);
  }

  private scan() {
    if (this.stopped) return;
    this.onState("suche");
    this.manager.startDeviceScan([UART_SERVICE], null, (err, dev) => {
      if (err) { setTimeout(() => this.scan(), 2000); return; }
      if (dev && (dev.name === DEVICE_NAME || dev.localName === DEVICE_NAME)) {
        this.manager.stopDeviceScan();
        this.connect(dev).catch(() => setTimeout(() => this.scan(), 2000));
      }
    });
    // Manche Boards senden die Service-UUID nicht im Advertising: nach 5 s ohne Filter suchen
    setTimeout(() => {
      if (this.device || this.stopped) return;
      this.manager.stopDeviceScan();
      this.manager.startDeviceScan(null, null, (err, dev) => {
        if (!err && dev && (dev.name === DEVICE_NAME || dev.localName === DEVICE_NAME)) {
          this.manager.stopDeviceScan();
          this.connect(dev).catch(() => setTimeout(() => this.scan(), 2000));
        }
      });
    }, 5000);
  }

  private async connect(dev: Device) {
    this.onState("verbinde");
    const d = await dev.connect({ timeout: 8000 });
    await d.discoverAllServicesAndCharacteristics();
    this.device = d;
    this.sub = d.monitorCharacteristicForService(UART_SERVICE, UART_TX, (err, ch) => {
      if (err || !ch?.value) return;
      for (const line of this.lines.push(fromBase64(ch.value))) {
        const msg = parseCarLine(line);
        if (msg) this.onMessage(msg);
      }
    });
    d.onDisconnected(() => {
      this.sub?.remove(); this.sub = null; this.device = null;
      if (!this.stopped) setTimeout(() => this.scan(), 1000);
    });
    this.onState("verbunden");
  }

  /** Sendet eine Befehlszeile. Befehle werden nacheinander geschrieben. */
  send(line: string) {
    const d = this.device;
    if (!d) return;
    this.queue = this.queue
      .then(() => d.writeCharacteristicWithoutResponseForService(UART_SERVICE, UART_RX, toBase64(line)))
      .catch(() => undefined);
  }

  get connected() { return this.device !== null; }

  stop() {
    this.stopped = true;
    this.manager.stopDeviceScan();
    this.sub?.remove();
    this.device?.cancelConnection().catch(() => undefined);
    this.device = null;
    this.onState("aus");
  }
}
