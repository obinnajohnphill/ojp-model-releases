"""Tests for llama-server transport, tool loop handling and Unicode paths."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = str(ROOT / "scripts")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

import ojp_backend as backend  # noqa: E402
import ojp_cli as cli  # noqa: E402


class FakeHandler(BaseHTTPRequestHandler):
    requests: list = []
    responses: list = []

    def log_message(self, fmt, *args):  # noqa: A003 - silence test server
        pass

    def _send(self, status: int, body: bytes, content_type: str = "application/json"):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):  # noqa: N802
        self.requests.append(("GET", self.path, None))
        status, body = self.responses.pop(0)
        self._send(status, body)

    def do_POST(self):  # noqa: N802
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b""
        payload = json.loads(raw.decode("utf-8")) if raw else None
        self.requests.append(("POST", self.path, payload))
        status, body = self.responses.pop(0)
        self._send(status, body)


class FakeServer:
    def __init__(self, results):
        self.results = list(results)
        self.payloads = []
        self.started = False
        self.stopped = False
        self.load_seconds = 0.42

    def start(self):
        self.started = True
        return self

    def stop(self):
        self.stopped = True

    def chat(self, payload, timeout=1800.0):
        self.payloads.append(payload)
        if not self.results:
            raise AssertionError("FakeServer received more requests than expected")
        result = self.results.pop(0)
        if isinstance(result, Exception):
            raise result
        return result


def make_result(**kwargs) -> backend.ChatResult:
    defaults = {
        "content": "",
        "reasoning": "",
        "tool_calls": [],
        "finish_reason": "stop",
        "usage": {},
        "timings": {},
    }
    defaults.update(kwargs)
    return backend.ChatResult(**defaults)


class ResponseParsing(unittest.TestCase):
    def test_parse_content_reasoning_and_tool_calls(self):
        payload = {
            "id": "chatcmpl-1",
            "choices": [
                {
                    "message": {
                        "role": "assistant",
                        "content": "final",
                        "reasoning_content": "thought",
                        "tool_calls": [
                            {
                                "id": "call_a",
                                "type": "function",
                                "function": {
                                    "name": "reverse_string",
                                    "arguments": '{"text": "abc"}',
                                },
                            },
                            {
                                "type": "function",
                                "function": {
                                    "name": "calculate",
                                    "arguments": {"expression": "2+2"},
                                },
                            },
                            {
                                "id": "call_c",
                                "function": {
                                    "name": "broken",
                                    "arguments": "{not json",
                                },
                            },
                            {
                                "id": "call_d",
                                "function": {"name": "missing", "arguments": None},
                            },
                        ],
                    },
                    "finish_reason": "stop",
                }
            ],
            "usage": {"prompt_tokens": 5, "completion_tokens": 7, "total_tokens": 12},
            "timings": {"predicted_per_second": 10.5},
        }
        result = backend.parse_chat_response(payload)
        self.assertEqual(result.content, "final")
        self.assertEqual(result.reasoning, "thought")
        self.assertEqual(result.finish_reason, "stop")
        self.assertEqual(result.usage["total_tokens"], 12)
        self.assertEqual(result.timings["predicted_per_second"], 10.5)
        self.assertEqual(len(result.tool_calls), 4)
        self.assertEqual(result.tool_calls[0].arguments, {"text": "abc"})
        self.assertIsNone(result.tool_calls[0].parse_error)
        self.assertEqual(result.tool_calls[1].arguments, {"expression": "2+2"})
        self.assertEqual(result.tool_calls[2].raw_arguments, "{not json")
        self.assertIsNotNone(result.tool_calls[2].parse_error)
        self.assertIsNotNone(result.tool_calls[3].parse_error)
        self.assertEqual(result.tool_calls[0].as_openai()["function"]["name"], "reverse_string")

    def test_parse_alternate_content_shapes_and_errors(self):
        payload = {
            "choices": [
                {
                    "message": {
                        "content": [{"type": "text", "text": "A"}, {"text": "B"}, "C"],
                        "reasoning": "fallback reasoning",
                    },
                    "finish_reason": "length",
                }
            ]
        }
        result = backend.parse_chat_response(payload)
        self.assertEqual(result.content, "ABC")
        self.assertEqual(result.reasoning, "fallback reasoning")
        with self.assertRaises(backend.BackendError):
            backend.parse_chat_response("not an object")
        with self.assertRaises(backend.BackendError):
            backend.parse_chat_response({"error": {"message": "model failed"}})
        with self.assertRaises(backend.BackendError):
            backend.parse_chat_response({"choices": []})

    def test_chat_and_health_over_loopback(self):
        FakeHandler.requests = []
        FakeHandler.responses = [
            (200, b'{"status":"ok"}'),
            (
                200,
                json.dumps(
                    {
                        "choices": [
                            {"message": {"content": "OK"}, "finish_reason": "stop"}
                        ],
                        "usage": {"completion_tokens": 1},
                    }
                ).encode("utf-8"),
            ),
            (500, b'{"error":{"message":"slot busy"}}'),
            (200, b"not-json"),
        ]
        server = ThreadingHTTPServer(("127.0.0.1", 0), FakeHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base_url = f"http://127.0.0.1:{server.server_address[1]}"
        try:
            self.assertTrue(backend.health_check(base_url))
            result = backend.chat_completion(
                base_url,
                {"model": "ojp-model", "messages": [{"role": "user", "content": "hi"}]},
                timeout=5,
            )
            self.assertEqual(result.content, "OK")
            self.assertEqual(FakeHandler.requests[1][0], "POST")
            self.assertEqual(FakeHandler.requests[1][1], "/v1/chat/completions")
            self.assertEqual(FakeHandler.requests[1][2]["messages"][0]["content"], "hi")
            with self.assertRaises(backend.BackendError) as ctx:
                backend.chat_completion(base_url, {}, timeout=5)
            self.assertIn("slot busy", str(ctx.exception))
            with self.assertRaises(backend.BackendError):
                backend.chat_completion(base_url, {}, timeout=5)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)

        self.assertFalse(backend.health_check("http://127.0.0.1:1"))
        self.assertFalse(backend.health_check("https://example.invalid"))
        with self.assertRaises(backend.BackendError):
            backend.chat_completion("https://example.invalid", {}, timeout=1)
        with self.assertRaises(backend.BackendError):
            backend.chat_completion("http://bad-url", {}, timeout=1)


class ToolLoop(unittest.TestCase):
    def config(self) -> dict:
        config = dict(cli.models.DEFAULT_CONFIG)
        config["max_tokens"] = 32
        config["request_timeout"] = 10
        return config

    def test_tool_call_round_trip(self):
        fake = FakeServer(
            [
                make_result(
                    tool_calls=[
                        backend.ToolCall(
                            id="call_1",
                            name="reverse_string",
                            arguments={"text": "desserts"},
                            raw_arguments='{"text":"desserts"}',
                        )
                    ],
                    finish_reason="tool_calls",
                    usage={"prompt_tokens": 10, "completion_tokens": 3, "total_tokens": 13},
                ),
                make_result(
                    content="stressed",
                    reasoning="used tool",
                    finish_reason="stop",
                    usage={"prompt_tokens": 20, "completion_tokens": 4, "total_tokens": 24},
                    timings={"predicted_per_second": 9.5},
                ),
            ]
        )
        turn = cli._agent_turn(
            fake,
            [{"role": "user", "content": "Reverse desserts."}],
            config=self.config(),
            effort="low",
            tools_enabled=True,
        )
        self.assertEqual(turn["answer"], "stressed")
        self.assertEqual(turn["rounds"], 2)
        self.assertEqual(turn["usage"]["total_tokens"], 37)
        self.assertEqual(turn["tool_executions"][0]["name"], "reverse_string")
        self.assertEqual(turn["tool_executions"][0]["result"]["result"], "stressed")
        self.assertEqual(len(fake.payloads), 2)
        self.assertIn("tools", fake.payloads[0])
        self.assertFalse(fake.payloads[0]["parallel_tool_calls"])
        tool_messages = [
            message for message in fake.payloads[1]["messages"] if message["role"] == "tool"
        ]
        self.assertEqual(len(tool_messages), 1)
        self.assertEqual(tool_messages[0]["tool_call_id"], "call_1")
        self.assertIn("stressed", tool_messages[0]["content"])
        self.assertEqual(fake.payloads[0]["reasoning_effort"], "low")

    def test_invalid_tool_arguments_are_reported_to_model(self):
        fake = FakeServer(
            [
                make_result(
                    tool_calls=[
                        backend.ToolCall(
                            id="call_bad",
                            name="reverse_string",
                            arguments={},
                            raw_arguments="{broken",
                            parse_error="Invalid JSON tool arguments",
                        )
                    ],
                    finish_reason="tool_calls",
                ),
                make_result(content="Sorry", finish_reason="stop"),
            ]
        )
        turn = cli._agent_turn(
            fake,
            [{"role": "user", "content": "x"}],
            config=self.config(),
            effort="low",
            tools_enabled=True,
        )
        self.assertEqual(turn["answer"], "Sorry")
        self.assertFalse(turn["tool_executions"][0]["result"]["ok"])
        self.assertIn("Invalid JSON", turn["tool_executions"][0]["result"]["error"])

    def test_tool_round_limit(self):
        def endless():
            return make_result(
                tool_calls=[
                    backend.ToolCall(
                        id="call_x",
                        name="reverse_string",
                        arguments={"text": "ab"},
                        raw_arguments='{"text":"ab"}',
                    )
                ],
                finish_reason="tool_calls",
            )

        fake = FakeServer([endless() for _ in range(cli.MAX_TOOL_ROUNDS + 2)])
        with self.assertRaises(cli.BackendCLIError):
            cli._agent_turn(
                fake,
                [{"role": "user", "content": "x"}],
                config=self.config(),
                effort="low",
                tools_enabled=True,
            )

    def test_adaptive_reasoning_escalates_on_incomplete_output(self):
        fake = FakeServer(
            [
                make_result(content="", finish_reason="length", usage={"total_tokens": 4}),
                make_result(content="OK", finish_reason="stop", usage={"total_tokens": 6}),
            ]
        )
        turn = cli._conversation_turn(
            fake,
            [{"role": "user", "content": "Say OK."}],
            config=self.config(),
            effort="low",
            effort_source="adaptive",
            tools_enabled=False,
        )
        self.assertEqual(turn["answer"], "OK")
        self.assertEqual(turn["reasoning_effort"], "medium")
        self.assertEqual(len(turn["attempts"]), 2)
        self.assertEqual([p["reasoning_effort"] for p in fake.payloads], ["low", "medium"])
        self.assertEqual(turn["usage"]["total_tokens"], 10)


class UnicodeBridgeAndLifecycle(unittest.TestCase):
    def test_windows_unicode_path_bridge_creates_ascii_paths(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source_dir = root / "Dossier-Ünicode-模型-Δ"
            source_dir.mkdir()
            model = source_dir / "poids-模型.gguf"
            model.write_bytes(b"model-content")
            template = source_dir / "modèle.jinja"
            template.write_text("{{ messages }}", encoding="utf-8")
            bridge = root / "bridge"
            bridged_model = backend.server_safe_path(
                model, allow_link=True, bridge_dir=bridge, windows=True
            )
            self.assertTrue(bridged_model.is_file())
            self.assertTrue(str(bridged_model).isascii())
            self.assertEqual(bridged_model.read_bytes(), b"model-content")
            self.assertEqual(os.stat(bridged_model).st_ino, os.stat(model).st_ino)
            again = backend.server_safe_path(
                model, allow_link=True, bridge_dir=bridge, windows=True
            )
            self.assertEqual(again, bridged_model)
            bridged_template = backend.server_safe_path(
                template, allow_link=False, bridge_dir=bridge, windows=True
            )
            self.assertTrue(str(bridged_template).isascii())
            self.assertEqual(bridged_template.read_text(encoding="utf-8"), "{{ messages }}")
            # ASCII Windows paths and POSIX paths pass through unchanged.
            ascii_path = root / "ascii.gguf"
            ascii_path.write_bytes(b"x")
            self.assertEqual(
                backend.server_safe_path(
                    ascii_path, allow_link=True, bridge_dir=bridge, windows=True
                ),
                ascii_path,
            )
            if os.name != "nt":
                self.assertEqual(
                    backend.server_safe_path(model, allow_link=True, bridge_dir=bridge),
                    model,
                )

    def test_server_command_contains_required_flags(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            model = root / "model.gguf"
            model.write_bytes(b"x")
            template = root / "template.jinja"
            template.write_text("{{ messages }}", encoding="utf-8")
            server = backend.LlamaServer(
                binary=root / "llama-server",
                model_path=model,
                chat_template=template,
                ctx_size=2048,
                gpu_layers=0,
                threads=4,
                extra_args=["--seed", "42"],
            )
            command = server.build_command()
            self.assertIn("--host", command)
            self.assertIn("127.0.0.1", command)
            self.assertIn("--jinja", command)
            self.assertIn("--no-ui", command)
            self.assertIn("--parallel", command)
            self.assertEqual(command[command.index("--ctx-size") + 1], "2048")
            self.assertEqual(command[command.index("--gpu-layers") + 1], "0")
            self.assertEqual(command[command.index("--threads") + 1], "4")
            self.assertEqual(command[-2:], ["--seed", "42"])
            self.assertEqual(command[command.index("--model") + 1], str(server.actual_model_path))
            self.assertEqual(
                command[command.index("--chat-template-file") + 1],
                str(server.actual_template_path),
            )

        server = backend.LlamaServer(
            binary=Path("/nonexistent/llama-server"),
            model_path=Path("/tmp/model.gguf"),
            chat_template=Path("/tmp/template.jinja"),
        )
        with self.assertRaises(backend.ServerStartupError):
            server.start()

    def test_template_and_prompt_resolution(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            template = root / "configs" / "ojp-chat-template.jinja"
            template.parent.mkdir()
            template.write_text("tmpl", encoding="utf-8")
            prompt = root / "configs" / "system-prompt.txt"
            prompt.write_text("prompt", encoding="utf-8")
            self.assertEqual(backend.resolve_template_path(root), template)
            self.assertEqual(backend.resolve_system_prompt(root), "prompt")
            custom = root / "custom template.jinja"
            custom.write_text("custom", encoding="utf-8")
            self.assertEqual(backend.resolve_template_path(root, str(custom)), custom)
            with self.assertRaises(Exception):
                backend.resolve_template_path(root, str(root / "missing.jinja"))
            (root / "configs" / "system-prompt.txt").unlink()
            with self.assertRaises(Exception):
                backend.resolve_system_prompt(root)


if __name__ == "__main__":
    unittest.main()
