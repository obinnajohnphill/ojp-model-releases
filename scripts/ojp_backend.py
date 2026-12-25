"""llama.cpp backend transport and llama-server process management.

The OJP CLI talks to a private loopback llama-server instance over the
OpenAI-compatible /v1/chat/completions endpoint. This keeps response parsing
clean: llama-server applies the OJP Jinja chat template, returns reasoning in
``reasoning_content`` and converts ATEM tool calls into structured
``tool_calls``.

Only the Python standard library is used.
"""

from __future__ import annotations

import hashlib
import http.client
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path

from ojp_platform import PlatformError, platform_key


class BackendError(RuntimeError):
    """Raised when the local llama-server backend fails."""


class ServerStartupError(BackendError):
    """Raised when llama-server does not become healthy."""


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict
    raw_arguments: str
    parse_error: str | None = None

    def as_openai(self) -> dict:
        return {
            "id": self.id,
            "type": "function",
            "function": {
                "name": self.name,
                "arguments": self.raw_arguments
                if self.parse_error is None
                else json.dumps(self.arguments, ensure_ascii=False),
            },
        }


@dataclass
class ChatResult:
    content: str = ""
    reasoning: str = ""
    tool_calls: list[ToolCall] = field(default_factory=list)
    finish_reason: str | None = None
    usage: dict = field(default_factory=dict)
    timings: dict = field(default_factory=dict)
    raw_message: dict = field(default_factory=dict)
    response_id: str | None = None


def _as_text(value) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        parts = []
        for item in value:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict):
                parts.append(str(item.get("text", "")))
        return "".join(parts)
    return str(value)


def parse_chat_response(payload: dict) -> ChatResult:
    """Parse an OpenAI-compatible chat completion response."""
    if not isinstance(payload, dict):
        raise BackendError("Backend returned a non-object JSON response")
    if "error" in payload and not payload.get("choices"):
        error = payload.get("error")
        if isinstance(error, dict):
            message = error.get("message") or json.dumps(error)
        else:
            message = str(error)
        raise BackendError(f"Backend error: {message}")
    choices = payload.get("choices") or []
    if not isinstance(choices, list) or not choices:
        raise BackendError("Backend returned no choices")
    choice = choices[0]
    message = choice.get("message") or {}
    if not isinstance(message, dict):
        raise BackendError("Backend returned a malformed message")

    tool_calls: list[ToolCall] = []
    for index, raw_call in enumerate(message.get("tool_calls") or []):
        if not isinstance(raw_call, dict):
            continue
        function = raw_call.get("function") or {}
        if not isinstance(function, dict):
            continue
        name = str(function.get("name") or "")
        raw_arguments = function.get("arguments")
        parse_error = None
        if isinstance(raw_arguments, dict):
            arguments = raw_arguments
            raw_arguments_text = json.dumps(arguments, ensure_ascii=False)
        elif isinstance(raw_arguments, str):
            raw_arguments_text = raw_arguments
            try:
                parsed = json.loads(raw_arguments) if raw_arguments.strip() else {}
            except ValueError as exc:
                arguments = {}
                parse_error = f"Invalid JSON tool arguments: {exc}"
            else:
                if isinstance(parsed, dict):
                    arguments = parsed
                else:
                    arguments = {}
                    parse_error = "Tool arguments must be a JSON object"
        else:
            arguments = {}
            raw_arguments_text = "{}"
            parse_error = "Missing tool arguments"
        call_id = str(raw_call.get("id") or f"call_{uuid.uuid4().hex[:12]}_{index}")
        tool_calls.append(
            ToolCall(
                id=call_id,
                name=name,
                arguments=arguments,
                raw_arguments=raw_arguments_text,
                parse_error=parse_error,
            )
        )

    return ChatResult(
        content=_as_text(message.get("content")),
        reasoning=_as_text(
            message.get("reasoning_content")
            if message.get("reasoning_content") is not None
            else message.get("reasoning")
        ),
        tool_calls=tool_calls,
        finish_reason=choice.get("finish_reason"),
        usage=payload.get("usage") if isinstance(payload.get("usage"), dict) else {},
        timings=payload.get("timings") if isinstance(payload.get("timings"), dict) else {},
        raw_message=message,
        response_id=payload.get("id"),
    )


def _loopback_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _http_request(
    host: str,
    port: int,
    method: str,
    path: str,
    body: dict | None,
    timeout: float,
) -> tuple[int, bytes]:
    connection = http.client.HTTPConnection(host, port, timeout=timeout)
    try:
        headers = {"Accept": "application/json"}
        data = None
        if body is not None:
            data = json.dumps(body, ensure_ascii=False).encode("utf-8")
            headers["Content-Type"] = "application/json"
        connection.request(method, path, body=data, headers=headers)
        response = connection.getresponse()
        payload = response.read()
        return response.status, payload
    except (OSError, http.client.HTTPException) as exc:
        raise BackendError(f"Request to llama-server failed: {exc}") from exc
    finally:
        connection.close()


def chat_completion(base_url: str, payload: dict, timeout: float) -> ChatResult:
    """POST /v1/chat/completions and parse the response."""
    if not base_url.startswith("http://"):
        raise BackendError("Only local http:// llama-server URLs are supported")
    rest = base_url[len("http://") :]
    host_port, _, _ = rest.partition("/")
    host, _, port_text = host_port.partition(":")
    if not host or not port_text.isdigit():
        raise BackendError(f"Malformed backend URL: {base_url}")
    status, raw = _http_request(
        host, int(port_text), "POST", "/v1/chat/completions", payload, timeout
    )
    text = raw.decode("utf-8", errors="replace")
    if status != 200:
        detail = text.strip() or f"HTTP {status}"
        try:
            parsed_error = json.loads(text)
        except ValueError:
            parsed_error = None
        if isinstance(parsed_error, dict):
            error = parsed_error.get("error")
            if isinstance(error, dict) and error.get("message"):
                detail = str(error["message"])
            elif isinstance(error, str):
                detail = error
        raise BackendError(f"llama-server returned HTTP {status}: {detail}")
    try:
        parsed = json.loads(text)
    except ValueError as exc:
        raise BackendError(f"llama-server returned invalid JSON: {exc}") from exc
    return parse_chat_response(parsed)


def _parse_loopback_url(base_url: str) -> tuple[str, int]:
    if not base_url.startswith("http://"):
        raise BackendError("Only local http:// llama-server URLs are supported")
    rest = base_url[len("http://") :]
    host_port, _, _ = rest.partition("/")
    host, _, port_text = host_port.partition(":")
    if not host or not port_text.isdigit():
        raise BackendError(f"Malformed backend URL: {base_url}")
    return host, int(port_text)


def stream_chat_completion(base_url: str, payload: dict, timeout: float):
    """Yield raw OpenAI-style SSE event objects from a streaming request."""
    host, port = _parse_loopback_url(base_url)
    connection = http.client.HTTPConnection(host, port, timeout=timeout)
    data = json.dumps({**payload, "stream": True}, ensure_ascii=False).encode("utf-8")
    headers = {
        "Accept": "text/event-stream",
        "Content-Type": "application/json",
    }
    try:
        connection.request("POST", "/v1/chat/completions", body=data, headers=headers)
        response = connection.getresponse()
        if response.status != 200:
            raw = response.read().decode("utf-8", errors="replace")
            detail = raw.strip() or f"HTTP {response.status}"
            try:
                parsed_error = json.loads(raw)
            except ValueError:
                parsed_error = None
            if isinstance(parsed_error, dict):
                error = parsed_error.get("error")
                if isinstance(error, dict) and error.get("message"):
                    detail = str(error["message"])
                elif isinstance(error, str):
                    detail = error
            raise BackendError(f"llama-server returned HTTP {response.status}: {detail}")
        while True:
            raw_line = response.readline()
            if not raw_line:
                break
            line = raw_line.decode("utf-8", errors="replace").strip()
            if not line or line.startswith(":"):
                continue
            if line.startswith("data:"):
                line = line[len("data:") :].strip()
            if line == "[DONE]":
                break
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if isinstance(event, dict):
                if "error" in event and not event.get("choices"):
                    error = event.get("error")
                    message = error.get("message") if isinstance(error, dict) else str(error)
                    raise BackendError(f"Backend error: {message}")
                yield event
    except (OSError, http.client.HTTPException) as exc:
        raise BackendError(f"Streaming request to llama-server failed: {exc}") from exc
    finally:
        connection.close()


def accumulate_stream(events) -> ChatResult:
    """Collect streaming delta events into a ChatResult compatible object."""
    content_parts: list[str] = []
    reasoning_parts: list[str] = []
    tool_calls: dict[int, dict] = {}
    finish_reason = None
    usage: dict = {}
    timings: dict = {}
    response_id = None
    for event in events:
        if not isinstance(event, dict):
            continue
        if event.get("id") and response_id is None:
            response_id = str(event.get("id"))
        if isinstance(event.get("usage"), dict):
            usage = event["usage"]
        if isinstance(event.get("timings"), dict):
            timings = event["timings"]
        for choice in event.get("choices") or []:
            if not isinstance(choice, dict):
                continue
            delta = choice.get("delta") or choice.get("message") or {}
            if not isinstance(delta, dict):
                continue
            piece = delta.get("content")
            if piece:
                content_parts.append(_as_text(piece))
            reasoning_piece = (
                delta.get("reasoning_content")
                if delta.get("reasoning_content") is not None
                else delta.get("reasoning")
            )
            if reasoning_piece:
                reasoning_parts.append(_as_text(reasoning_piece))
            for raw_call in delta.get("tool_calls") or []:
                if not isinstance(raw_call, dict):
                    continue
                index = int(raw_call.get("index") or 0)
                entry = tool_calls.setdefault(
                    index,
                    {
                        "id": raw_call.get("id") or f"call_stream_{index}",
                        "type": "function",
                        "function": {"name": "", "arguments": ""},
                    },
                )
                if raw_call.get("id"):
                    entry["id"] = raw_call["id"]
                function = raw_call.get("function") or {}
                if isinstance(function, dict):
                    if function.get("name"):
                        entry["function"]["name"] = (
                            entry["function"]["name"] + str(function["name"])
                            if not entry["function"]["name"].endswith(str(function["name"]))
                            else entry["function"]["name"]
                        )
                    if function.get("arguments") is not None:
                        args_piece = function["arguments"]
                        if isinstance(args_piece, dict):
                            args_piece = json.dumps(args_piece, ensure_ascii=False)
                        entry["function"]["arguments"] += str(args_piece)
            if choice.get("finish_reason"):
                finish_reason = choice["finish_reason"]
    message = {
        "role": "assistant",
        "content": "".join(content_parts),
        "reasoning_content": "".join(reasoning_parts),
    }
    if tool_calls:
        message["tool_calls"] = [tool_calls[key] for key in sorted(tool_calls)]
    payload = {
        "id": response_id,
        "choices": [{"message": message, "finish_reason": finish_reason}],
        "usage": usage,
        "timings": timings,
    }
    return parse_chat_response(payload)


def health_check(base_url: str, timeout: float = 2.0) -> bool:
    """Return True when llama-server reports healthy."""
    rest = base_url[len("http://") :] if base_url.startswith("http://") else ""
    host_port, _, _ = rest.partition("/")
    host, _, port_text = host_port.partition(":")
    if not host or not port_text.isdigit():
        return False
    try:
        status, raw = _http_request(host, int(port_text), "GET", "/health", None, timeout)
    except BackendError:
        return False
    if status != 200:
        return False
    if raw.strip() in (b"", b"ok"):
        return True
    try:
        data = json.loads(raw.decode("utf-8", errors="replace"))
    except ValueError:
        return False
    return isinstance(data, dict) and data.get("status") in ("ok", "no slot available")


# ---------------------------------------------------------------------------
# Windows Unicode path bridge
# ---------------------------------------------------------------------------


def _is_ascii(text: str) -> bool:
    try:
        text.encode("ascii")
        return True
    except UnicodeEncodeError:
        return False


def _ascii_bridge_dir() -> Path | None:
    candidates: list[Path] = []
    env = os.environ.get("OJP_ASCII_BRIDGE_DIR")
    if env:
        candidates.append(Path(env))
    temp = Path(tempfile.gettempdir())
    candidates.append(temp / "ojp-model-bridge")
    public = os.environ.get("PUBLIC")
    if public:
        candidates.append(Path(public) / "OJP-Model" / "bridge")
    else:
        candidates.append(Path("C:\\Users\\Public") / "OJP-Model" / "bridge")
    for candidate in candidates:
        try:
            candidate = candidate.resolve()
            if not _is_ascii(str(candidate)):
                continue
            candidate.mkdir(parents=True, exist_ok=True)
            return candidate
        except OSError:
            continue
    return None


def _windows_short_path(path: Path) -> Path | None:
    """Return an ASCII 8.3 Windows path for *path* when the volume provides one."""
    if os.name != "nt":
        return None
    try:
        import ctypes

        buffer = ctypes.create_unicode_buffer(32768)
        length = ctypes.windll.kernel32.GetShortPathNameW(
            str(path), buffer, len(buffer)
        )
        if length and _is_ascii(buffer.value):
            return Path(buffer.value)
    except Exception:
        return None
    return None


def _windows_directory_bridge(path: Path, bridge: Path) -> Path | None:
    """Create an ASCII directory junction to *path*.parent (same or other drive)."""
    if os.name != "nt":
        return None
    parent = path.parent.resolve()
    digest = hashlib.sha256(str(parent).encode("utf-8")).hexdigest()[:16]
    link = bridge / f"dir-{digest}"
    if link.is_dir():
        candidate = link / path.name
        if candidate.exists():
            return candidate
    try:
        completed = subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(link), str(parent)],
            capture_output=True,
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if completed.returncode != 0:
        return None
    candidate = link / path.name
    return candidate if candidate.exists() else None


def server_safe_path(
    path: Path,
    *,
    allow_link: bool,
    bridge_dir: Path | None = None,
    windows: bool | None = None,
) -> Path:
    """Return a path llama-server can open on the host filesystem.

    POSIX platforms and ASCII Windows paths are returned unchanged. On Windows
    the llama.cpp server executable uses narrow ``main(int argc, char **argv)``
    arguments, so non-ASCII argument paths are bridged through an ASCII-only
    directory: first via the volume's 8.3 short name, then hard links for model
    files (no data duplication), directory junctions for non-ASCII parents and
    copies for small template files. If no bridge can be created the original
    path is used as a best-effort fallback.

    ``windows`` is an internal testing hook; production callers omit it.
    """
    path = Path(path)
    is_windows = (os.name == "nt") if windows is None else bool(windows)
    if not is_windows:
        return path
    text = str(path)
    if _is_ascii(text):
        return path
    short = _windows_short_path(path) if windows is None else None
    if short is not None:
        return short
    bridge = bridge_dir or _ascii_bridge_dir()
    if bridge is None:
        return path
    try:
        bridge.mkdir(parents=True, exist_ok=True)
        if not _is_ascii(str(bridge.resolve())):
            return path
    except OSError:
        return path
    try:
        stat = path.stat()
    except OSError:
        return path
    digest = hashlib.sha256(
        f"{path.resolve()}|{stat.st_size}|{stat.st_mtime_ns}".encode("utf-8")
    ).hexdigest()[:24]
    suffix = path.suffix if _is_ascii(path.suffix) else ".dat"
    target = bridge / f"{digest}{suffix}"
    if target.exists():
        return target
    if allow_link:
        try:
            os.link(path, target)
            return target
        except OSError:
            pass
        junction = _windows_directory_bridge(path, bridge)
        if junction is not None and _is_ascii(str(junction)):
            return junction
        try:
            os.symlink(path, target)
            return target
        except OSError:
            pass
        return path
    try:
        shutil.copy2(path, target)
        return target
    except OSError:
        return path


# ---------------------------------------------------------------------------
# llama-server process manager
# ---------------------------------------------------------------------------


class LlamaServer:
    """Manage a loopback llama-server child process."""

    def __init__(
        self,
        binary: Path,
        model_path: Path,
        chat_template: Path,
        *,
        platform: str | None = None,
        ctx_size: int = 4096,
        gpu_layers: int | str = "auto",
        threads: int | None = None,
        batch_size: int | None = None,
        ubatch_size: int | None = None,
        cache_type_k: str | None = None,
        cache_type_v: str | None = None,
        mmap: bool = True,
        mlock: bool = False,
        flash_attn: str = "auto",
        startup_timeout: int = 300,
        log_path: Path | None = None,
        alias: str = "ojp-model",
        port: int | None = None,
        extra_args: list[str] | None = None,
        env: dict | None = None,
        fallback_binary: Path | None = None,
    ):
        self.binary = Path(binary)
        self.fallback_binary = Path(fallback_binary) if fallback_binary else None
        self.fallback_used = False
        self.model_path = Path(model_path)
        self.chat_template = Path(chat_template)
        self.platform = platform or platform_key()
        self.ctx_size = int(ctx_size)
        self.gpu_layers = gpu_layers
        self.threads = threads
        self.batch_size = batch_size
        self.ubatch_size = ubatch_size
        self.cache_type_k = cache_type_k
        self.cache_type_v = cache_type_v
        self.mmap = bool(mmap)
        self.mlock = bool(mlock)
        self.flash_attn = flash_attn
        self.startup_timeout = int(startup_timeout)
        self.log_path = Path(log_path) if log_path else None
        self.alias = alias
        self.port = port or _loopback_port()
        self.extra_args = list(extra_args or [])
        self.env = dict(env) if env is not None else None
        self.process: subprocess.Popen | None = None
        self.actual_template_path: Path | None = None
        self.actual_model_path: Path | None = None
        self.started_at: float | None = None
        self.load_seconds: float | None = None
        self._log_file = None

    @property
    def base_url(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    def build_command(self) -> list[str]:
        template_path = server_safe_path(self.chat_template, allow_link=False)
        model_path = server_safe_path(self.model_path, allow_link=True)
        self.actual_template_path = template_path
        self.actual_model_path = model_path
        command = [
            str(self.binary),
            "--host",
            "127.0.0.1",
            "--port",
            str(self.port),
            "--model",
            str(model_path),
            "--alias",
            self.alias,
            "--jinja",
            "--chat-template-file",
            str(template_path),
            "--ctx-size",
            str(self.ctx_size),
            "--parallel",
            "1",
            "--no-ui",
        ]
        if self.gpu_layers != "auto":
            command.extend(["--gpu-layers", str(self.gpu_layers)])
        if self.threads is not None:
            command.extend(["--threads", str(self.threads)])
        if self.batch_size:
            command.extend(["--batch-size", str(self.batch_size)])
        if self.ubatch_size:
            command.extend(["--ubatch-size", str(self.ubatch_size)])
        if self.cache_type_k and self.cache_type_k != "f16":
            command.extend(["--cache-type-k", str(self.cache_type_k)])
        if self.cache_type_v and self.cache_type_v != "f16":
            command.extend(["--cache-type-v", str(self.cache_type_v)])
        if not self.mmap:
            command.append("--no-mmap")
        if self.mlock:
            command.append("--mlock")
        if self.flash_attn and self.flash_attn != "auto":
            command.extend(["--flash-attn", str(self.flash_attn)])
        command.extend(self.extra_args)
        return command

    def _tail_log(self, lines: int = 20) -> str:
        if not self.log_path or not self.log_path.is_file():
            return ""
        try:
            text = self.log_path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return ""
        return "\n".join(text.splitlines()[-lines:])

    def start(self) -> "LlamaServer":
        try:
            return self._start_once()
        except ServerStartupError as first_error:
            if (
                self.fallback_binary
                and self.fallback_binary.resolve() != self.binary.resolve()
                and self.gpu_layers != 0
            ):
                self.binary = self.fallback_binary
                self.gpu_layers = 0
                self.fallback_used = True
                try:
                    return self._start_once()
                except ServerStartupError as second_error:
                    raise ServerStartupError(
                        f"GPU backend failed and CPU fallback also failed.\n"
                        f"GPU error: {first_error}\nCPU fallback error: {second_error}"
                    ) from second_error
            raise

    def _start_once(self) -> "LlamaServer":
        if self.process is not None:
            raise BackendError("llama-server is already running")
        if self.log_path:
            self.log_path.parent.mkdir(parents=True, exist_ok=True)
        command = self.build_command()
        env = dict(self.env) if self.env is not None else dict(os.environ)
        kwargs: dict = {
            "stdin": subprocess.DEVNULL,
            "stdout": subprocess.DEVNULL,
            "stderr": subprocess.DEVNULL,
            "env": env,
        }
        if os.name == "nt":
            kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        else:
            kwargs["start_new_session"] = True
        if self.log_path:
            self.log_path.parent.mkdir(parents=True, exist_ok=True)
            self._log_file = self.log_path.open("wb")
            kwargs["stdout"] = self._log_file
            kwargs["stderr"] = subprocess.STDOUT
        started = time.monotonic()
        try:
            self.process = subprocess.Popen(command, **kwargs)
        except OSError as exc:
            if self._log_file:
                self._log_file.close()
                self._log_file = None
            raise ServerStartupError(
                f"Failed to start llama-server at {self.binary}: {exc}"
            ) from exc
        finally:
            if self._log_file:
                self._log_file.close()
                self._log_file = None
        self.started_at = started
        deadline = started + self.startup_timeout
        while time.monotonic() < deadline:
            exit_code = self.process.poll()
            if exit_code is not None:
                tail = self._tail_log()
                self.process = None
                hint = ""
                if exit_code in (-4, 132, 3221225501, -1073741795):
                    hint = (
                        "\nDiagnostic: illegal instruction (CPU lacks instructions required by "
                        "the selected runtime variant). Install a baseline/x86-64-v2 runtime "
                        "variant or set OJP_CPU_VARIANT to a compatible variant."
                    )
                raise ServerStartupError(
                    f"llama-server exited during startup with code {exit_code}."
                    + hint
                    + (f"\nRecent log output:\n{tail}" if tail else "")
                )
            if health_check(self.base_url, timeout=2.0):
                self.load_seconds = time.monotonic() - started
                return self
            time.sleep(0.25)
        self.stop()
        tail = self._tail_log()
        raise ServerStartupError(
            f"llama-server did not become healthy within {self.startup_timeout} seconds."
            + (f"\nRecent log output:\n{tail}" if tail else "")
        )

    def stop(self, timeout: float = 15.0) -> None:
        process = self.process
        self.process = None
        if process is None:
            return
        if process.poll() is not None:
            return
        try:
            process.terminate()
        except OSError:
            return
        try:
            process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            try:
                process.kill()
            except OSError:
                pass
            try:
                process.wait(timeout=5.0)
            except subprocess.TimeoutExpired:
                pass

    def chat(self, payload: dict, timeout: float = 1800.0) -> ChatResult:
        return chat_completion(self.base_url, payload, timeout=timeout)

    def chat_stream(self, payload: dict, timeout: float = 1800.0, on_event=None) -> ChatResult:
        """Perform a streaming request, optionally forwarding delta events."""
        def events():
            for event in stream_chat_completion(self.base_url, payload, timeout=timeout):
                if on_event is not None:
                    on_event(event)
                yield event

        return accumulate_stream(events())

    def __enter__(self) -> "LlamaServer":
        return self.start()

    def __exit__(self, exc_type, exc, tb) -> None:
        self.stop()


def resolve_template_path(root: Path, explicit: str | None = None) -> Path:
    if explicit:
        path = Path(explicit).expanduser()
        if not path.is_file():
            raise PlatformError(f"Chat template file not found: {path}")
        return path
    path = root / "configs" / "ojp-chat-template.jinja"
    if not path.is_file():
        raise PlatformError(f"Packaged OJP chat template not found: {path}")
    return path


def resolve_system_prompt(root: Path, explicit: str | None = None) -> str:
    if explicit:
        path = Path(explicit).expanduser()
        if not path.is_file():
            raise PlatformError(f"System prompt file not found: {path}")
        return path.read_text(encoding="utf-8")
    path = root / "configs" / "system-prompt.txt"
    if not path.is_file():
        raise PlatformError(f"Packaged OJP system prompt not found: {path}")
    return path.read_text(encoding="utf-8")

