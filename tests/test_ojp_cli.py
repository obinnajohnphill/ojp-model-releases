"""CLI command, configuration and fake-backend integration tests."""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = str(ROOT / "scripts")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

import ojp_backend as backend  # noqa: E402
import ojp_cli as cli  # noqa: E402
import ojp_models as models  # noqa: E402
import ojp_platform as plat  # noqa: E402


def gguf_string(text: str) -> bytes:
    raw = text.encode("utf-8")
    return len(raw).to_bytes(8, "little") + raw


def make_gguf(architecture: str = "muse-glimmer") -> bytes:
    entries = [
        ("general.architecture", 8, architecture),
        ("general.name", 8, "Synthetic Muse Glimmer"),
        ("general.file_type", 4, 4),
    ]
    data = b"GGUF" + (3).to_bytes(4, "little") + (0).to_bytes(8, "little")
    data += len(entries).to_bytes(8, "little")
    for key, value_type, value in entries:
        data += gguf_string(key) + value_type.to_bytes(4, "little")
        if value_type == 8:
            data += gguf_string(value)
        else:
            data += int(value).to_bytes(4, "little")
    return data


class FakeServer:
    def __init__(self, results):
        self.results = list(results)
        self.payloads = []
        self.started = False
        self.stopped = False
        self.load_seconds = 0.25

    def start(self):
        self.started = True
        return self

    def stop(self):
        self.stopped = True

    def chat(self, payload, timeout=1800.0):
        self.payloads.append(payload)
        result = self.results.pop(0)
        if isinstance(result, Exception):
            raise result
        return result


def chat_result(**kwargs) -> backend.ChatResult:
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


class CLITestCase(unittest.TestCase):
    def setUp(self):
        self._temp = tempfile.TemporaryDirectory()
        self.temp = Path(self._temp.name)
        self.home = self.temp / "høme-模型"
        self.env = {"OJP_HOME": str(self.home)}

    def tearDown(self):
        self._temp.cleanup()

    def run_cli(self, argv, *, env=None, stdin=None):
        merged = dict(self.env)
        if env is not None:
            merged.update(env)
        out = io.StringIO()
        err = io.StringIO()
        old_stdin = sys.stdin
        if stdin is not None:
            sys.stdin = io.StringIO(stdin)
        try:
            with mock.patch.dict(os.environ, merged, clear=True):
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                    try:
                        rc = cli.main(argv)
                    except SystemExit as exc:
                        rc = exc.code if isinstance(exc.code, int) else 1
        finally:
            sys.stdin = old_stdin
        return rc, out.getvalue(), err.getvalue()

    def run_json(self, argv, **kwargs):
        rc, out, err = self.run_cli(argv, **kwargs)
        try:
            payload = json.loads(out)
        except ValueError as exc:
            self.fail(f"CLI did not return JSON (rc={rc}): stdout={out!r} stderr={err!r}: {exc}")
        return rc, payload, err


class BasicCommands(CLITestCase):
    def test_version_models_and_config(self):
        rc, out, err = self.run_cli(["--version"])
        self.assertEqual(rc, 0)
        self.assertIn(f"OJP Model {plat.OJP_VERSION}", out + err)

        rc, payload, err = self.run_json(["models", "--json"])
        self.assertEqual(rc, 0, err)
        self.assertEqual(len(payload["models"]), 9)
        default = [row for row in payload["models"] if row["default"]]
        self.assertEqual(len(default), 1)
        self.assertEqual(default[0]["key"], "iq2_m")
        self.assertTrue(default[0]["verified_inference"])
        self.assertTrue(str(payload["models_dir"]).startswith(str(self.home)))

        rc, out, err = self.run_cli(["config", "path"])
        self.assertEqual(rc, 0, err)
        self.assertEqual(out.strip(), str(self.home / "config.json"))
        rc, out, err = self.run_cli(["config", "list"])
        self.assertIn("ctx_size=", out)
        rc, out, err = self.run_cli(["config", "set", "ctx_size", "4096"])
        self.assertEqual(rc, 0, err)
        rc, out, err = self.run_cli(["config", "set", "tool_policy", "never"])
        self.assertEqual(rc, 0, err)
        rc, out, err = self.run_cli(["config", "set", "gpu_layers", "cpu"])
        self.assertEqual(rc, 0, err)
        stored = json.loads((self.home / "config.json").read_text(encoding="utf-8"))
        self.assertEqual(stored["ctx_size"], 4096)
        self.assertEqual(stored["tool_policy"], "never")
        self.assertEqual(stored["gpu_layers"], 0)

        rc, payload, err = self.run_json(
            ["config", "show", "--json"], env={"OJP_MAX_TOKENS": "77"}
        )
        self.assertEqual(rc, 0, err)
        self.assertEqual(payload["effective"]["max_tokens"], 77)
        self.assertEqual(payload["effective"]["ctx_size"], 4096)
        self.assertEqual(payload["environment_overrides"]["OJP_MAX_TOKENS"], "77")
        rc, out, err = self.run_cli(["config", "get", "max_tokens"], env={"OJP_MAX_TOKENS": "77"})
        self.assertEqual(out.strip(), "77")
        rc, out, err = self.run_cli(["config", "unset", "ctx_size"])
        self.assertEqual(rc, 0, err)
        self.assertNotIn("ctx_size", json.loads((self.home / "config.json").read_text(encoding="utf-8")))
        rc, out, err = self.run_cli(["config", "set", "ctx_size", "1"])
        self.assertEqual(rc, 3)
        self.assertIn("ctx_size", err)
        rc, out, err = self.run_cli(["config", "set", "nonsense", "1"])
        self.assertEqual(rc, 3)
        rc, out, err = self.run_cli(["config", "set", "model", "not_a_model"])
        self.assertEqual(rc, 3)

    def test_fast_path_ask_and_chat_without_runtime(self):
        rc, payload, err = self.run_json(
            ["ask", "Calculate 4 multiplied by 7. Return only the number.", "--json"]
        )
        self.assertEqual(rc, 0, err)
        self.assertEqual(payload["answer"], "28")
        self.assertTrue(payload["fast_path"])
        self.assertEqual(payload["tool_executions"][0]["name"], "calculate")
        self.assertEqual(payload["model"]["kind"], "fast_path")

        rc, out, err = self.run_cli(
            ["ask", "Calculate 4 multiplied by 7. Return only the number.", "--no-fast-path", "--json"]
        )
        self.assertEqual(rc, 4)
        self.assertEqual(out, "")
        self.assertIn("download iq2_m", err)
        self.assertIn("Model file not found", err)

        rc, out, err = self.run_cli(["ask", "-"], stdin="Calculate 4 multiplied by 7. Return only the number.\n")
        self.assertEqual(rc, 0, err)
        self.assertEqual(out.strip(), "28")

        rc, out, err = self.run_cli(
            ["chat"],
            stdin=(
                "Calculate 4 multiplied by 7. Return only the number.\n"
                "/help\n"
                "/tools never\n"
                "/reasoning low\n"
                "/history\n"
                "/reset\n"
                "/exit\n"
            ),
        )
        self.assertEqual(rc, 0, err)
        self.assertIn("28", out)
        self.assertIn("Tool policy: never", out)
        self.assertIn("Reasoning mode: low", out)
        self.assertIn("Conversation history cleared", out)

    def test_empty_and_whitespace_prompts(self):
        rc, out, err = self.run_cli(["ask", ""])
        self.assertEqual(rc, 3)
        self.assertIn("Prompt is empty", err)
        rc, out, err = self.run_cli(["ask", "-"], stdin="   \n")
        self.assertEqual(rc, 3)

    def test_verify_local_model_commands(self):
        model_dir = self.temp / "Dossier-模型-Δ"
        model_dir.mkdir()
        model = model_dir / "synthetic.gguf"
        data = make_gguf()
        model.write_bytes(data)
        digest = hashlib.sha256(data).hexdigest()

        rc, payload, err = self.run_json(
            ["verify", "--model-path", str(model), "--sha256", digest, "--json"]
        )
        self.assertEqual(rc, 0, err)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["sha256"], digest)
        self.assertEqual(payload["architecture"], "muse-glimmer")
        self.assertEqual(payload["size"], len(data))

        rc, out, err = self.run_cli(
            ["verify", "--model-path", str(model), "--sha256", "0" * 64, "--json"]
        )
        self.assertEqual(rc, 4)
        self.assertIn("SHA-256 mismatch", err)

        wrong = model_dir / "other.gguf"
        wrong.write_bytes(make_gguf(architecture="llama"))
        rc, out, err = self.run_cli(["verify", "--model-path", str(wrong)])
        self.assertEqual(rc, 4)
        self.assertIn("Unexpected GGUF architecture", err)

        rc, out, err = self.run_cli(["verify", "--model-path", str(model_dir / "missing.gguf")])
        self.assertEqual(rc, 4)
        self.assertIn("not found", err)

        rc, out, err = self.run_cli(["verify", "iq2_m"])
        self.assertEqual(rc, 4)
        self.assertIn("download iq2_m", err)

    def test_smoke_command(self):
        rc, payload, err = self.run_json(["smoke", "--skip-runtime", "--json"])
        self.assertEqual(rc, 0, err)
        self.assertTrue(payload["ok"])
        self.assertEqual(len(payload["results"]), 8)
        self.assertTrue(all(item["ok"] for item in payload["results"]))

        missing = str(self.temp / "no-such-llama-server")
        rc, payload, err = self.run_json(
            ["smoke", "--json"], env={"OJP_LLAMA_SERVER": missing}
        )
        self.assertEqual(rc, 1)
        self.assertFalse(payload["ok"])
        failed = [item for item in payload["results"] if not item["ok"]]
        self.assertEqual(len(failed), 1)
        self.assertIn(failed[0]["name"], ("runtime-found", "runtime-version"))

    def test_doctor_checks(self):
        with mock.patch("ojp_platform.discover_server_binary", return_value=(None, "not found")):
            rc, payload, err = self.run_json(["doctor", "--json"])
        self.assertEqual(rc, 1)
        self.assertFalse(payload["ok"])
        statuses = {check["name"]: check["status"] for check in payload["checks"]}
        self.assertEqual(statuses["runtime"], "fail")
        self.assertEqual(statuses["model"], "warn")
        self.assertEqual(statuses["platform"], "ok")
        self.assertEqual(statuses["fast-path"], "ok")

        with mock.patch("ojp_platform.discover_server_binary", return_value=(None, "not found")):
            rc, payload, err = self.run_json(["doctor", "--require-model", "--json"])
        self.assertEqual(rc, 1)
        statuses = {check["name"]: check["status"] for check in payload["checks"]}
        self.assertEqual(statuses["model"], "fail")

        model = self.temp / "local.gguf"
        model.write_bytes(make_gguf())
        pin = {
            "ok": True,
            "version": plat.LLAMA_CPP_VERSION,
            "build": plat.LLAMA_CPP_BUILD,
            "commit": plat.LLAMA_CPP_COMMIT_SHORT,
            "error": None,
        }
        with mock.patch(
            "ojp_platform.discover_server_binary",
            return_value=(self.temp / "llama-server", "configured"),
        ), mock.patch("ojp_platform.server_version", return_value=pin):
            rc, payload, err = self.run_json(
                ["doctor", "--json"], env={"OJP_MODEL_PATH": str(model)}
            )
        self.assertEqual(rc, 0, err)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["warnings"], 0)
        statuses = {check["name"]: check["status"] for check in payload["checks"]}
        self.assertEqual(statuses["runtime"], "ok")
        self.assertEqual(statuses["model"], "ok")

        bad_home = self.temp / "bad-home"
        bad_home.mkdir()
        (bad_home / "config.json").write_text("{not json", encoding="utf-8")
        rc, payload, err = self.run_json(
            ["doctor", "--json"], env={"OJP_HOME": str(bad_home)}
        )
        self.assertEqual(rc, 1)
        statuses = {check["name"]: check["status"] for check in payload["checks"]}
        self.assertEqual(statuses["config"], "fail")


class FakeBackendCLI(CLITestCase):
    def setUp(self):
        super().setUp()
        self.model = self.temp / "local-模型.gguf"
        self.model.write_bytes(make_gguf())
        self.version = {
            "ok": True,
            "version": plat.LLAMA_CPP_VERSION,
            "build": plat.LLAMA_CPP_BUILD,
            "commit": plat.LLAMA_CPP_COMMIT_SHORT,
            "error": None,
        }

    def patch_runtime(self):
        return [
            mock.patch(
                "ojp_platform.discover_server_binary",
                return_value=(self.temp / "fake-server", "configured"),
            ),
            mock.patch("ojp_platform.server_version", return_value=self.version),
        ]

    def test_ask_tool_loop_with_fake_backend(self):
        fake = FakeServer(
            [
                chat_result(
                    tool_calls=[
                        backend.ToolCall(
                            id="call_1",
                            name="reverse_string",
                            arguments={"text": "desserts"},
                            raw_arguments='{"text":"desserts"}',
                        )
                    ],
                    finish_reason="tool_calls",
                    usage={"prompt_tokens": 8, "completion_tokens": 2, "total_tokens": 10},
                ),
                chat_result(
                    content="stressed",
                    reasoning="I used the reverse tool.",
                    finish_reason="stop",
                    usage={"prompt_tokens": 12, "completion_tokens": 3, "total_tokens": 15},
                    timings={"predicted_per_second": 9.0},
                ),
            ]
        )
        patches = self.patch_runtime() + [mock.patch("ojp_cli._make_server", return_value=fake)]
        with contextlib.ExitStack() as stack:
            for patch in patches:
                stack.enter_context(patch)
            rc, payload, err = self.run_json(
                [
                    "ask",
                    "Use a tool to reverse the word desserts and return the result.",
                    "--model-path",
                    str(self.model),
                    "--no-fast-path",
                    "--tools",
                    "always",
                    "--reasoning",
                    "low",
                    "--max-tokens",
                    "64",
                    "--json",
                ]
            )
        self.assertEqual(rc, 0, err)
        self.assertEqual(payload["answer"], "stressed")
        self.assertEqual(payload["rounds"], 2)
        self.assertEqual(payload["model"]["kind"], "local")
        self.assertEqual(payload["runtime"]["source"], "configured")
        self.assertEqual(payload["tool_executions"][0]["result"]["result"], "stressed")
        self.assertEqual(payload["usage"]["total_tokens"], 25)
        self.assertTrue(fake.started)
        self.assertTrue(fake.stopped)
        self.assertEqual(len(fake.payloads), 2)
        self.assertEqual(fake.payloads[0]["reasoning_effort"], "low")
        self.assertIn("tools", fake.payloads[0])

    def test_ask_backend_errors_and_missing_answer(self):
        patches = self.patch_runtime()
        failing = FakeServer([backend.BackendError("server exploded")])
        with contextlib.ExitStack() as stack:
            for patch in patches:
                stack.enter_context(patch)
            stack.enter_context(mock.patch("ojp_cli._make_server", return_value=failing))
            rc, out, err = self.run_cli(
                [
                    "ask",
                    "Tell me something",
                    "--model-path",
                    str(self.model),
                    "--no-fast-path",
                    "--json",
                ]
            )
        self.assertEqual(rc, 5)
        self.assertIn("server exploded", err)
        self.assertTrue(failing.stopped)

        patches = self.patch_runtime()
        empty = FakeServer([chat_result(content="", finish_reason="length")])
        with contextlib.ExitStack() as stack:
            for patch in patches:
                stack.enter_context(patch)
            stack.enter_context(mock.patch("ojp_cli._make_server", return_value=empty))
            rc, out, err = self.run_cli(
                [
                    "ask",
                    "Tell me something",
                    "--model-path",
                    str(self.model),
                    "--no-fast-path",
                    "--reasoning",
                    "low",
                    "--json",
                ]
            )
        self.assertEqual(rc, 5)
        self.assertIn("no final answer", err)

    def test_ask_missing_runtime(self):
        with mock.patch(
            "ojp_platform.discover_server_binary", return_value=(None, "not found")
        ):
            rc, out, err = self.run_cli(
                [
                    "ask",
                    "Tell me something",
                    "--model-path",
                    str(self.model),
                    "--no-fast-path",
                ]
            )
        self.assertEqual(rc, 5)
        self.assertIn("llama-server runtime was not found", err)

    def test_chat_with_fake_backend(self):
        fake = FakeServer([chat_result(content="Hello from OJP", finish_reason="stop")])
        patches = self.patch_runtime() + [mock.patch("ojp_cli._make_server", return_value=fake)]
        with contextlib.ExitStack() as stack:
            for patch in patches:
                stack.enter_context(patch)
            rc, out, err = self.run_cli(
                [
                    "chat",
                    "--model-path",
                    str(self.model),
                    "--no-fast-path",
                    "--tools",
                    "never",
                ],
                stdin="Say hello\n/exit\n",
            )
        self.assertEqual(rc, 0, err)
        self.assertIn("Hello from OJP", out)
        self.assertTrue(fake.started)
        self.assertTrue(fake.stopped)
        self.assertEqual(len(fake.payloads), 1)

    def test_benchmark_with_fake_backend(self):
        fake = FakeServer(
            [
                chat_result(
                    content="answer one",
                    finish_reason="stop",
                    usage={"prompt_tokens": 10, "completion_tokens": 4, "total_tokens": 14},
                    timings={"predicted_per_second": 10.0},
                ),
                chat_result(
                    content="answer two",
                    finish_reason="stop",
                    usage={"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
                    timings={"predicted_per_second": 11.0},
                ),
            ]
        )
        report_path = self.temp / "bench-report-模型.json"
        patches = self.patch_runtime() + [mock.patch("ojp_cli._make_server", return_value=fake)]
        with contextlib.ExitStack() as stack:
            for patch in patches:
                stack.enter_context(patch)
            rc, payload, err = self.run_json(
                [
                    "benchmark",
                    "--model-path",
                    str(self.model),
                    "--max-tokens",
                    "16",
                    "--runs",
                    "2",
                    "--output",
                    str(report_path),
                    "--json",
                ]
            )
        self.assertEqual(rc, 0, err)
        self.assertEqual(len(payload["runs"]), 2)
        self.assertEqual(payload["runs"][0]["completion_tokens"], 4)
        self.assertTrue(payload["runs"][0]["tokens_per_second"] > 0)
        saved = json.loads(report_path.read_text(encoding="utf-8"))
        self.assertEqual(saved["model"]["kind"], "local")
        self.assertEqual(saved["runs"][1]["answer"], "answer two")
        self.assertTrue(fake.stopped)

    def test_smoke_run_model(self):
        fake = FakeServer([chat_result(content="OK", finish_reason="stop")])
        patches = self.patch_runtime() + [mock.patch("ojp_cli._make_server", return_value=fake)]
        with contextlib.ExitStack() as stack:
            for patch in patches:
                stack.enter_context(patch)
            rc, payload, err = self.run_json(
                [
                    "smoke",
                    "--run-model",
                    "--model-path",
                    str(self.model),
                    "--no-fast-path",
                    "--json",
                ]
            )
        self.assertEqual(rc, 0, err)
        self.assertTrue(payload["ok"])
        names = {item["name"]: item for item in payload["results"]}
        self.assertTrue(names["run-model"]["ok"])
        self.assertEqual(names["run-model"]["detail"]["answer"], "OK")


if __name__ == "__main__":
    unittest.main()
