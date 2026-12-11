"""Unit tests for the SrPotato telemetry API."""

import importlib.util
import json
import threading
import unittest
import urllib.request
from http.server import HTTPServer
from pathlib import Path
from unittest import mock

MODULE_PATH = (
    Path(__file__).resolve().parent.parent
    / "configs"
    / "nodo1_debian13"
    / "usr"
    / "local"
    / "bin"
    / "telemetry_api.py"
)


def load_telemetry_module():
    spec = importlib.util.spec_from_file_location("telemetry_api", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


telemetry_api = load_telemetry_module()


class TestParseApache(unittest.TestCase):
    def test_none_or_empty_returns_down(self):
        expected = {"up": False, "accesses": 0, "busy": 0, "idle": 0, "req_sec": 0.0}
        self.assertEqual(telemetry_api.parse_apache(None), expected)
        self.assertEqual(telemetry_api.parse_apache(""), expected)

    def test_valid_server_status_auto(self):
        sample = "\n".join(
            [
                "127.0.0.1",
                "ServerVersion: Apache/2.4.62 (Debian)",
                "Total Accesses: 1234",
                "Total kBytes: 5678",
                "ReqPerSec: 2.75",
                "BusyWorkers: 3",
                "IdleWorkers: 7",
            ]
        )
        result = telemetry_api.parse_apache(sample)
        self.assertEqual(
            result,
            {
                "up": True,
                "accesses": 1234,
                "busy": 3,
                "idle": 7,
                "req_sec": 2.75,
            },
        )

    def test_partial_output_defaults_missing_fields(self):
        result = telemetry_api.parse_apache("Total Accesses: 42\n")
        self.assertEqual(
            result,
            {
                "up": True,
                "accesses": 42,
                "busy": 0,
                "idle": 0,
                "req_sec": 0.0,
            },
        )


class TestParseNginx(unittest.TestCase):
    def test_none_or_empty_returns_down(self):
        expected = {"up": False, "active": 0, "requests": 0}
        self.assertEqual(telemetry_api.parse_nginx(None), expected)
        self.assertEqual(telemetry_api.parse_nginx(""), expected)

    def test_valid_stub_status(self):
        sample = "\n".join(
            [
                "Active connections: 4 ",
                "server accepts handled requests",
                " 120 120 345 ",
                "Reading: 0 Writing: 1 Waiting: 3 ",
            ]
        )
        result = telemetry_api.parse_nginx(sample)
        self.assertEqual(
            result,
            {
                "up": True,
                "active": 4,
                "requests": 345,
            },
        )


class TestTelemetryHandler(unittest.TestCase):
    def test_do_get_returns_aggregated_json(self):
        nginx_payload = (
            "Active connections: 2\n"
            "server accepts handled requests\n"
            " 50 50 180\n"
            "Reading: 0 Writing: 1 Waiting: 1\n"
        )
        node1_payload = (
            "Total Accesses: 90\n"
            "ReqPerSec: 1.5\n"
            "BusyWorkers: 1\n"
            "IdleWorkers: 4\n"
        )
        node2_payload = (
            "Total Accesses: 110\n"
            "ReqPerSec: 2.25\n"
            "BusyWorkers: 2\n"
            "IdleWorkers: 3\n"
        )

        def fake_fetch(url):
            if "8090/nginx_status" in url:
                return nginx_payload
            if "8080/server-status" in url:
                return node1_payload
            if "172.31.46.234/server-status" in url:
                return node2_payload
            return None

        server = HTTPServer(("127.0.0.1", 0), telemetry_api.Handler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()

        try:
            with mock.patch.object(telemetry_api, "fetch", side_effect=fake_fetch):
                with urllib.request.urlopen(
                    f"http://127.0.0.1:{port}/api/telemetry", timeout=3
                ) as resp:
                    self.assertEqual(resp.status, 200)
                    self.assertEqual(resp.headers.get("Content-Type"), "application/json")
                    self.assertEqual(resp.headers.get("Cache-Control"), "no-store")
                    body = json.loads(resp.read().decode("utf-8"))

            self.assertEqual(
                body,
                {
                    "nginx": {"up": True, "active": 2, "requests": 180},
                    "node1": {
                        "up": True,
                        "accesses": 90,
                        "busy": 1,
                        "idle": 4,
                        "req_sec": 1.5,
                    },
                    "node2": {
                        "up": True,
                        "accesses": 110,
                        "busy": 2,
                        "idle": 3,
                        "req_sec": 2.25,
                    },
                },
            )
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)


if __name__ == "__main__":
    unittest.main()
