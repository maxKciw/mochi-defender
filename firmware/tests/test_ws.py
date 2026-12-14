import asyncio
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))
import mochi_ws as ws  # noqa: E402


def client_frame(text, mask=b"\x01\x02\x03\x04"):
    data = text.encode()
    return bytes((0x81, 0x80 | len(data))) + mask + bytes(b ^ mask[i & 3] for i, b in enumerate(data))


class WsTest(unittest.TestCase):
    def test_accept_key_rfc_beispiel(self):
        self.assertEqual(ws.accept_key(b"dGhlIHNhbXBsZSBub25jZQ=="), b"s3pPLMBiTxaQ9kYGzzhZRbK+xOo=")

    def test_encode_text(self):
        self.assertEqual(ws.encode_text("S IDLE 0 10"), b"\x81\x0bS IDLE 0 10")
        self.assertEqual(len(ws.encode_text("x" * 300)), 127)

    def test_read_frame_maskiert(self):
        async def run():
            r = asyncio.StreamReader()
            r.feed_data(client_frame("D 10 -20\n") + b"\x88\x80\x00\x00\x00\x00")
            first = await ws.read_frame(r)
            second = await ws.read_frame(r)
            return first, second
        first, second = asyncio.run(run())
        self.assertEqual(first, (1, b"D 10 -20\n"))
        self.assertEqual(second, (8, b""))

    def test_read_frame_zu_gross(self):
        async def run():
            r = asyncio.StreamReader()
            r.feed_data(b"\x81\xfe\x10\x00")
            return await ws.read_frame(r)
        self.assertIsNone(asyncio.run(run()))

    def test_handshake_und_befehl_ueber_socket(self):
        async def run():
            got = []
            link = ws.WsLink(got.append, port=0)
            server = await asyncio.start_server(link._client, "127.0.0.1", 0)
            port = server.sockets[0].getsockname()[1]
            r, w = await asyncio.open_connection("127.0.0.1", port)
            w.write(b"GET / HTTP/1.1\r\nHost: x\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                    b"Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\nSec-WebSocket-Version: 13\r\n\r\n")
            head = await r.readuntil(b"\r\n\r\n")
            w.write(client_frame("T\n"))
            await w.drain()
            await asyncio.sleep(0.05)
            connected = link.connected
            link.send("A T 1")
            await link._flush()
            reply = await r.readexactly(7)
            w.close()
            await w.wait_closed()
            await asyncio.sleep(0.05)
            server.close()
            await server.wait_closed()
            return head, got, connected, reply
        head, got, connected, reply = asyncio.run(run())
        self.assertIn(b"101 Switching Protocols", head)
        self.assertIn(b"s3pPLMBiTxaQ9kYGzzhZRbK+xOo=", head)
        self.assertEqual(got, ["T"])
        self.assertTrue(connected)
        self.assertEqual(reply, b"\x81\x05A T 1")


if __name__ == "__main__":
    unittest.main()
