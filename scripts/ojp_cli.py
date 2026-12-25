#!/usr/bin/env python3
"""OJP Model cross-platform command-line runner.

The CLI is standard-library only. It reuses the verified OJP deterministic
compute engine, reasoning policy, tool policy, tool registry and ATEM protocol
while delegating GGUF inference to a locally managed llama.cpp llama-server
process (bundled runtime or configured executable).

Supported platforms: macOS arm64/x86_64 (universal), Linux x86_64 and
Windows x86_64. Foundation weights are never bundled; they are downloaded from
the pinned upstream source to OJP_HOME/models and verified with SHA-256.
"""

from __future__ import annotations

import argparse
import json
import os
import platform as std_platform
import sys
import tempfile
import time
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import ojp_backend as backend  # noqa: E402
import ojp_cpu  # noqa: E402
import ojp_gpu  # noqa: E402
import ojp_models as models  # noqa: E402
import ojp_platform as plat  # noqa: E402
from ojp_atem import parse_generation  # noqa: E402
from ojp_compute import route_request  # noqa: E402
from ojp_reasoning import escalate_reasoning, select_reasoning  # noqa: E402
from ojp_tool_policy import select_tools  # noqa: E402
from ojp_tool_registry import execute_tool, get_tool_schemas  # noqa: E402

EXIT_OK = 0
EXIT_ERROR = 3
EXIT_VERIFY = 4
EXIT_BACKEND = 5
EXIT_INTERRUPTED = 130

MAX_TOOL_ROUNDS = 5
MAX_TOOL_CALLS = 8
CHAT_HISTORY_MESSAGES = 12


class CLIError(RuntimeError):
    exit_code = EXIT_ERROR


class VerificationCLIError(CLIError):
    exit_code = EXIT_VERIFY


class BackendCLIError(CLIError):
    exit_code = EXIT_BACKEND


def _print_json(payload) -> None:
    print(json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False))


def _error(message: str, exit_code: int) -> int:
    print(f"Error: {message}", file=sys.stderr)
    return exit_code


def _normalise_model_key(value: str) -> str:
    key = value.strip().lower()
    if key in models.MODEL_REGISTRY:
        return key
    for candidate, entry in models.MODEL_REGISTRY.items():
        if entry["quant"].lower() == key or entry["filename"].lower() == key:
            return candidate
    available = ", ".join(models.MODEL_REGISTRY)
    raise CLIError(f"Unknown quantisation {value!r}. Available: {available}")


def _model_entry_for(config: dict) -> tuple[dict | None, Path, str]:
    env = os.environ
    paths = models.paths_for(env=env)
    info = models.selected_model_info(config, paths)
    if info["kind"] == "registry":
        return info["entry"], info["path"], "registry"
    return None, info["path"], "local"


def _effective(paths: dict[str, Path], args, *, overrides: dict | None = None) -> dict:
    merged = dict(overrides or {})
    for key in models.CONFIG_KEYS:
        if hasattr(args, key):
            value = getattr(args, key)
            if value is not None:
                merged[key] = value
    try:
        return models.effective_config(paths, env=os.environ, overrides=merged)
    except models.ModelError as exc:
        raise CLIError(str(exc)) from exc


def _add_config_overrides(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--model", help="Quantisation registry key (for example iq2_m)")
    parser.add_argument("--model-path", help="Path to a verified local Muse Glimmer GGUF file")
    parser.add_argument(
        "--profile",
        choices=models.PROFILE_CHOICES,
        help="Runtime memory profile: low-memory, balanced, performance or gpu",
    )
    parser.add_argument("--ctx-size", type=int, help="Context window size (default: 8192)")
    parser.add_argument("--max-tokens", type=int, help="Maximum generated tokens per request")
    parser.add_argument("--batch-size", help="Prompt batch size or auto")
    parser.add_argument("--ubatch-size", help="Micro-batch size or auto")
    parser.add_argument(
        "--cache-type-k",
        help="KV cache type for K (f16, q8_0, q4_0, ...)",
    )
    parser.add_argument(
        "--cache-type-v",
        help="KV cache type for V (f16, q8_0, q4_0, ...)",
    )
    parser.add_argument("--gpu-layers", help="GPU layers: auto, cpu/0, or an integer")
    parser.add_argument(
        "--backend",
        choices=models.BACKEND_CHOICES,
        help="Inference backend: auto, cpu, cuda, vulkan, metal or rocm",
    )
    parser.add_argument(
        "--cpu-variant",
        choices=("auto",) + models.CPU_VARIANT_CHOICES,
        help="Force a bundled CPU runtime variant",
    )
    parser.add_argument("--threads", type=int, help="CPU threads for generation (default: automatic)")
    parser.add_argument(
        "--mmap",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Use memory-mapped model loading (default: enabled)",
    )
    parser.add_argument(
        "--mlock",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Lock model in RAM with mlock (default: disabled)",
    )
    parser.add_argument(
        "--flash-attn",
        choices=models.FLASH_ATTN_CHOICES,
        help="Flash attention mode (auto, on, off)",
    )
    parser.add_argument("--temperature", type=float, help="Sampling temperature (default: 0.0)")
    parser.add_argument("--seed", type=int, help="Sampling seed (default: 42)")
    parser.add_argument(
        "--reasoning",
        choices=models.REASONING_CHOICES,
        help="Reasoning effort: auto (adaptive), low, medium, high or xhigh",
    )
    parser.add_argument(
        "--tools",
        "--tool-policy",
        dest="tool_policy",
        choices=("auto", "always", "never"),
        help="Tool policy: auto (heuristic), always or never",
    )
    parser.add_argument(
        "--fast-path",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Enable or disable the exact deterministic fast path",
    )
    parser.add_argument("--request-timeout", type=int, help="Per-request timeout in seconds")
    parser.add_argument("--startup-timeout", type=int, help="Server startup timeout in seconds")
    parser.add_argument("--server-binary", help="Path to a llama-server executable")


def _add_runtime_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--chat-template", help="Override the OJP chat template file")
    parser.add_argument("--system-prompt", help="Override the OJP system prompt file")
    parser.add_argument(
        "--show-reasoning",
        action="store_true",
        help="Print internal reasoning to stderr",
    )
    parser.add_argument(
        "--stream",
        action="store_true",
        help="Stream response tokens as they are generated (text output only)",
    )
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON")


def _load_config_and_paths(args) -> tuple[dict, dict[str, Path]]:
    env = os.environ
    paths = models.paths_for(env=env)
    config = _effective(paths, args)
    return config, paths


def _resolve_runtime(config: dict, paths: dict[str, Path]) -> tuple[Path, str]:
    root = plat.package_root()
    try:
        binary, source = plat.discover_server_binary(
            config=config,
            env=os.environ,
            root=root,
            home=paths["home"],
        )
    except plat.PlatformError as exc:
        raise BackendCLIError(str(exc)) from exc
    if binary is None:
        key = plat.platform_key()
        exe = plat.server_executable_name()
        expected = root / "runtime" / key / exe
        raise BackendCLIError(
            "llama-server runtime was not found.\n"
            f"Expected a bundled executable at {expected} (or set OJP_LLAMA_SERVER).\n"
            "Install or extract the runtime archive for this platform, then run "
            "'ojp-model doctor'."
        )
    return binary, source


def _validate_selected_model(config: dict, paths: dict[str, Path], *, full_hash: bool = False) -> dict:
    info = models.selected_model_info(config, paths)
    path = info["path"]
    if not path.is_file():
        if info["kind"] == "registry":
            entry = info["entry"]
            raise VerificationCLIError(
                f"Model file not found: {path}\n"
                f"Run 'ojp-model download {info['key']}' to download and verify "
                f"{entry['quant']} ({entry['size'] / (1024 ** 3):.2f} GiB)."
            )
        raise VerificationCLIError(f"Configured model file not found: {path}")
    try:
        if info["kind"] == "registry":
            verified = models.verify_managed_model(
                path,
                info["entry"],
                full_hash=full_hash,
            )
        else:
            gguf = models.validate_local_model(path)
            sha = None
            # Local models are validated structurally on every run; full
            # verification is available via 'ojp-model verify --model-path'.
            verified = {
                "ok": True,
                "path": str(path),
                "sha256": sha,
                "size": path.stat().st_size,
                "metadata": gguf,
                "registry": None,
            }
    except models.VerificationError as exc:
        raise VerificationCLIError(str(exc)) from exc
    except models.ModelError as exc:
        raise CLIError(str(exc)) from exc
    return {
        "kind": info["kind"],
        "path": str(path),
        "registry": info.get("key"),
        "quant": info.get("quant"),
        "sha256": verified.get("sha256"),
        "size": verified.get("size"),
        "metadata": verified.get("metadata", {}),
    }


def _make_server(
    *,
    config: dict,
    paths: dict[str, Path],
    model_path: Path,
    binary: Path,
    args,
) -> backend.LlamaServer:
    root = plat.package_root()
    try:
        template = backend.resolve_template_path(root, getattr(args, "chat_template", None))
    except plat.PlatformError as exc:
        raise CLIError(str(exc)) from exc
    gpu_layers = config["gpu_layers"]
    if config.get("backend") == "cpu" and gpu_layers == "auto":
        gpu_layers = 0
    fallback_binary = None
    if config.get("backend", "auto") == "auto":
        try:
            fallback_binary = plat.select_cpu_fallback(binary, config=config, env=os.environ)
        except Exception:
            fallback_binary = None
    return backend.LlamaServer(
        binary=binary,
        fallback_binary=fallback_binary,
        model_path=model_path,
        chat_template=template,
        platform=plat.platform_key(),
        ctx_size=config["ctx_size"],
        gpu_layers=gpu_layers,
        threads=config["threads"],
        batch_size=config.get("batch_size"),
        ubatch_size=config.get("ubatch_size"),
        cache_type_k=config.get("cache_type_k"),
        cache_type_v=config.get("cache_type_v"),
        mmap=config.get("mmap", True),
        mlock=config.get("mlock", False),
        flash_attn=config.get("flash_attn", "auto"),
        startup_timeout=config["startup_timeout"],
        log_path=paths["logs"] / "llama-server.log",
    )


def _system_prompt(args) -> str:
    try:
        return backend.resolve_system_prompt(
            plat.package_root(), getattr(args, "system_prompt", None)
        )
    except plat.PlatformError as exc:
        raise CLIError(str(exc)) from exc


def _chat_payload(
    messages: list[dict],
    *,
    config: dict,
    effort: str,
    tools_enabled: bool,
) -> dict:
    payload = {
        "model": "ojp-model",
        "messages": messages,
        "max_tokens": config["max_tokens"],
        "temperature": config["temperature"],
        "seed": config["seed"],
        "stream": False,
        "reasoning_effort": effort,
        "parallel_tool_calls": False,
    }
    if tools_enabled:
        payload["tools"] = get_tool_schemas()
        payload["tool_choice"] = "auto"
    return payload


def _agent_turn(
    server: backend.LlamaServer,
    messages: list[dict],
    *,
    config: dict,
    effort: str,
    tools_enabled: bool,
    stream: bool = False,
    on_delta=None,
) -> dict:
    working = [dict(message) for message in messages]
    reasoning_parts: list[str] = []
    tool_trace: list[dict] = []
    usage = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
    timings: dict = {}
    finish_reason = None
    rounds = 0
    total_calls = 0

    while True:
        payload = _chat_payload(
            working,
            config=config,
            effort=effort,
            tools_enabled=tools_enabled,
        )
        try:
            if stream and hasattr(server, "chat_stream") and on_delta is not None:
                def forward(event):
                    for choice in event.get("choices") or []:
                        delta = choice.get("delta") or {}
                        if isinstance(delta, dict) and delta.get("content"):
                            on_delta(str(delta.get("content")))

                result = server.chat_stream(
                    payload,
                    timeout=float(config["request_timeout"]),
                    on_event=forward,
                )
            else:
                result = server.chat(payload, timeout=float(config["request_timeout"]))
        except backend.BackendError as exc:
            raise BackendCLIError(str(exc)) from exc
        rounds += 1
        finish_reason = result.finish_reason
        timings = result.timings or {}
        for key in usage:
            value = result.usage.get(key)
            if isinstance(value, (int, float)):
                usage[key] += int(value)
        if result.reasoning:
            reasoning_parts.append(result.reasoning)

        if result.tool_calls:
            if rounds > MAX_TOOL_ROUNDS or total_calls + len(result.tool_calls) > MAX_TOOL_CALLS:
                raise BackendCLIError(
                    f"Tool execution limit exceeded (maximum {MAX_TOOL_ROUNDS} rounds and "
                    f"{MAX_TOOL_CALLS} tool calls per turn)"
                )
            assistant_message = {
                "role": "assistant",
                "content": result.content,
                "tool_calls": [call.as_openai() for call in result.tool_calls],
            }
            if result.reasoning:
                assistant_message["reasoning_content"] = result.reasoning
            working.append(assistant_message)
            for call in result.tool_calls:
                total_calls += 1
                if call.parse_error:
                    tool_result = {
                        "ok": False,
                        "tool": call.name,
                        "error": call.parse_error,
                    }
                else:
                    tool_result = execute_tool(call.name, call.arguments)
                tool_trace.append(
                    {
                        "round": rounds,
                        "name": call.name,
                        "arguments": call.arguments,
                        "result": tool_result,
                    }
                )
                working.append(
                    {
                        "role": "tool",
                        "tool_call_id": call.id,
                        "name": call.name,
                        "content": json.dumps(tool_result, ensure_ascii=False),
                    }
                )
            continue

        return {
            "answer": result.content,
            "reasoning": "\n".join(part for part in reasoning_parts if part),
            "tool_executions": tool_trace,
            "usage": usage,
            "timings": timings,
            "finish_reason": finish_reason,
            "rounds": rounds,
        }


def _conversation_turn(
    server: backend.LlamaServer,
    messages: list[dict],
    *,
    config: dict,
    effort: str,
    effort_source: str,
    tools_enabled: bool,
    stream: bool = False,
    on_delta=None,
) -> dict:
    """Run one conversation turn, adapting reasoning on incomplete output."""
    current = effort
    attempts: list[dict] = []
    combined_reasoning: list[str] = []
    combined_tools: list[dict] = []
    total_usage = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
    total_rounds = 0
    last: dict = {}

    while True:
        turn = _agent_turn(
            server,
            messages,
            config=config,
            effort=current,
            tools_enabled=tools_enabled,
            stream=stream,
            on_delta=on_delta,
        )
        total_rounds += turn["rounds"]
        for key in total_usage:
            value = turn["usage"].get(key)
            if isinstance(value, (int, float)):
                total_usage[key] += int(value)
        if turn["reasoning"]:
            combined_reasoning.append(turn["reasoning"])
        combined_tools.extend(turn["tool_executions"])
        answer = (turn["answer"] or "").strip()
        incomplete = (
            not turn["tool_executions"]
            and (not answer or turn["finish_reason"] == "length")
        )
        attempts.append(
            {
                "effort": current,
                "finish_reason": turn["finish_reason"],
                "answer_length": len(answer),
                "tool_calls": len(turn["tool_executions"]),
                "rounds": turn["rounds"],
                "usage": turn["usage"],
            }
        )
        last = turn
        if not incomplete or effort_source != "adaptive" or current == "xhigh":
            break
        current = escalate_reasoning(current)

    return {
        "answer": last.get("answer", ""),
        "reasoning": "\n".join(part for part in combined_reasoning if part),
        "tool_executions": combined_tools,
        "usage": total_usage,
        "timings": last.get("timings", {}),
        "finish_reason": last.get("finish_reason"),
        "rounds": total_rounds,
        "attempts": attempts,
        "reasoning_effort": current,
    }


def _run_ask(
    question: str,
    *,
    config: dict,
    paths: dict[str, Path],
    args,
) -> dict:
    started = time.monotonic()
    policy = select_tools(question, config["tool_policy"])
    effort_info = select_reasoning(question, config["reasoning"])
    effort = effort_info["effort"]
    model_info = None
    runtime_info = None
    base = {
        "question": question,
        "reasoning_effort": effort,
        "reasoning_source": effort_info.get("source"),
        "tool_policy": policy,
        "fast_path": False,
        "tool_executions": [],
        "reasoning": "",
        "model": None,
        "runtime": None,
        "usage": {},
        "timings": {},
        "finish_reason": None,
    }

    if config["fast_path"]:
        routed = route_request(question)
        if routed is not None:
            base.update(
                {
                    "answer": routed["answer"],
                    "fast_path": True,
                    "tool_executions": [
                        {
                            "round": 0,
                            "name": routed["tool"],
                            "arguments": {},
                            "result": {
                                "ok": True,
                                "tool": routed["tool"],
                                "result": routed["answer"],
                            },
                            "fast_path": True,
                        }
                    ],
                    "elapsed_seconds": round(time.monotonic() - started, 3),
                    "model": {"kind": "fast_path", "quant": None, "path": None},
                    "runtime": None,
                }
            )
            return base

    model_info = _validate_selected_model(config, paths)
    binary, source = _resolve_runtime(config, paths)
    version = plat.server_version(binary)
    runtime_info = {
        "path": str(binary),
        "source": source,
        "requested_path": str(binary),
        "version": version.get("version"),
        "build": version.get("build"),
        "commit": version.get("commit"),
        "ok": version.get("ok"),
    }
    server = _make_server(
        config=config,
        paths=paths,
        model_path=Path(model_info["path"]),
        binary=binary,
        args=args,
    )
    system_prompt = _system_prompt(args)
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": question},
    ]
    stream = bool(getattr(args, "stream", False)) and not bool(getattr(args, "json", False))
    streamed = {"active": False}

    def on_delta(text: str) -> None:
        streamed["active"] = True
        sys.stdout.write(text)
        sys.stdout.flush()

    started_server = False
    try:
        server.start()
        started_server = True
        turn = _conversation_turn(
            server,
            messages,
            config=config,
            effort=effort,
            effort_source=effort_info.get("source", "adaptive"),
            tools_enabled=bool(policy["enabled"]),
            stream=stream,
            on_delta=on_delta if stream else None,
        )
    finally:
        if started_server:
            server.stop()
    runtime_info["fallback_used"] = bool(getattr(server, "fallback_used", False))
    runtime_info["effective_path"] = str(getattr(server, "binary", binary))
    runtime_info["effective_gpu_layers"] = getattr(server, "gpu_layers", config["gpu_layers"])
    if streamed["active"]:
        sys.stdout.write("\n")
        sys.stdout.flush()
        base["streamed"] = True

    if not (turn["answer"] or "").strip() and not turn["tool_executions"]:
        raise BackendCLIError(
            "The model returned no final answer"
            + (f" (finish_reason={turn['finish_reason']})" if turn["finish_reason"] else "")
            + ". Try increasing --max-tokens or reasoning effort."
        )

    base.update(
        {
            "answer": turn["answer"],
            "reasoning": turn["reasoning"],
            "reasoning_effort": turn["reasoning_effort"],
            "attempts": turn["attempts"],
            "tool_executions": turn["tool_executions"],
            "usage": turn["usage"],
            "timings": turn["timings"],
            "finish_reason": turn["finish_reason"],
            "rounds": turn["rounds"],
            "model": model_info,
            "runtime": runtime_info,
            "load_seconds": round(server.load_seconds or 0.0, 3),
            "elapsed_seconds": round(time.monotonic() - started, 3),
        }
    )
    return base


def cmd_ask(args) -> int:
    question = args.prompt
    if question is None or question == "-":
        if sys.stdin.isatty() and question is None:
            raise CLIError("Provide a prompt argument or pipe it on stdin")
        question = sys.stdin.read()
    question = question.strip()
    if not question:
        raise CLIError("Prompt is empty")
    config, paths = _load_config_and_paths(args)
    result = _run_ask(question, config=config, paths=paths, args=args)
    if args.json:
        _print_json(result)
        return EXIT_OK
    if args.show_reasoning:
        reasoning = result.get("reasoning") or ""
        if reasoning:
            print("--- reasoning ---", file=sys.stderr)
            print(reasoning, file=sys.stderr)
            print("--- answer ---", file=sys.stderr)
    if not result.get("streamed"):
        print(result["answer"])
    return EXIT_OK


def cmd_chat(args) -> int:
    config, paths = _load_config_and_paths(args)
    system_prompt = _system_prompt(args)
    history: list[dict] = []
    server: backend.LlamaServer | None = None
    binary: Path | None = None
    model_path: Path | None = None
    interactive = sys.stdin.isatty()
    reasoning_mode = config["reasoning"]
    tool_mode = config["tool_policy"]

    def ensure_server() -> backend.LlamaServer:
        nonlocal server, binary, model_path
        if server is not None:
            return server
        model_info = _validate_selected_model(config, paths)
        model_path = Path(model_info["path"])
        runtime_binary, _source = _resolve_runtime(config, paths)
        binary = runtime_binary
        server = _make_server(
            config=config,
            paths=paths,
            model_path=model_path,
            binary=binary,
            args=args,
        )
        server.start()
        return server

    try:
        if interactive:
            print(
                f"OJP Model {plat.OJP_VERSION} interactive chat. "
                "Type /help for commands, /exit to quit."
            )
        while True:
            try:
                if interactive:
                    line = input("OJP> ")
                else:
                    line = sys.stdin.readline()
                    if line == "":
                        break
                    line = line.rstrip("\n")
            except EOFError:
                break
            except KeyboardInterrupt:
                print()
                break
            question = line.strip()
            if not question:
                continue
            if question in ("/exit", "/quit"):
                break
            if question == "/help":
                print(
                    "/exit, /quit      Exit\n"
                    "/reset            Clear conversation history\n"
                    "/reasoning LEVEL  auto, low, medium, high or xhigh\n"
                    "/tools MODE       auto, always or never\n"
                    "/history          Show stored conversation turns"
                )
                continue
            if question == "/reset":
                history.clear()
                print("Conversation history cleared.")
                continue
            if question == "/history":
                for item in history:
                    print(f"{item['role']}: {item['content']}")
                continue
            if question.startswith("/reasoning"):
                parts = question.split(maxsplit=1)
                level = parts[1].strip() if len(parts) > 1 else ""
                if level not in models.REASONING_CHOICES:
                    print(
                        f"Usage: /reasoning {'|'.join(models.REASONING_CHOICES)}",
                        file=sys.stderr,
                    )
                else:
                    reasoning_mode = level
                    print(f"Reasoning mode: {level}")
                continue
            if question.startswith("/tools"):
                parts = question.split(maxsplit=1)
                mode = parts[1].strip() if len(parts) > 1 else ""
                if mode not in ("auto", "always", "never"):
                    print("Usage: /tools auto|always|never", file=sys.stderr)
                else:
                    tool_mode = mode
                    print(f"Tool policy: {mode}")
                continue
            if question.startswith("/"):
                print(f"Unknown command: {question}. Type /help.", file=sys.stderr)
                continue

            run_config = dict(config)
            run_config["reasoning"] = reasoning_mode
            run_config["tool_policy"] = tool_mode
            streamed_answer = False
            fast = route_request(question) if run_config["fast_path"] else None
            if fast is not None:
                answer = fast["answer"]
                reasoning = ""
                tool_executions = []
            else:
                active = ensure_server()
                policy = select_tools(question, tool_mode)
                reasoning_info = select_reasoning(question, reasoning_mode)
                messages = (
                    [{"role": "system", "content": system_prompt}]
                    + history
                    + [{"role": "user", "content": question}]
                )
                stream = bool(getattr(args, "stream", False))
                streamed = {"active": False}

                def on_delta(text: str) -> None:
                    streamed["active"] = True
                    sys.stdout.write(text)
                    sys.stdout.flush()

                try:
                    turn = _conversation_turn(
                        active,
                        messages,
                        config=run_config,
                        effort=reasoning_info["effort"],
                        effort_source=reasoning_info.get("source", "adaptive"),
                        tools_enabled=bool(policy["enabled"]),
                        stream=stream,
                        on_delta=on_delta if stream else None,
                    )
                except KeyboardInterrupt:
                    print("\nCancelled.", file=sys.stderr)
                    continue
                if streamed["active"]:
                    sys.stdout.write("\n")
                    sys.stdout.flush()
                    streamed_answer = True
                answer = turn["answer"]
                reasoning = turn["reasoning"]
                tool_executions = turn["tool_executions"]
                if not (answer or "").strip() and not tool_executions:
                    print("Error: the model returned no final answer.", file=sys.stderr)
                    continue

            for item in tool_executions:
                print(
                    f"[tool] {item['name']}({json.dumps(item['arguments'], ensure_ascii=False)})"
                    f" -> {json.dumps(item['result'], ensure_ascii=False)}",
                    file=sys.stderr,
                )
            if args.show_reasoning and reasoning:
                print("--- reasoning ---", file=sys.stderr)
                print(reasoning, file=sys.stderr)
                print("--- answer ---", file=sys.stderr)
            if not streamed_answer:
                print(answer)
                sys.stdout.flush()
            history.append({"role": "user", "content": question})
            history.append({"role": "assistant", "content": answer})
            if len(history) > CHAT_HISTORY_MESSAGES:
                del history[: len(history) - CHAT_HISTORY_MESSAGES]
    finally:
        if server is not None:
            server.stop()
    return EXIT_OK


def cmd_models(args) -> int:
    env = os.environ
    paths = models.paths_for(env=env)
    rows = []
    for key, entry in models.MODEL_REGISTRY.items():
        path = models.resolve_managed_path(entry, paths)
        installed = path.is_file()
        status = "missing"
        if installed:
            if path.stat().st_size == entry["size"]:
                status = "installed"
            else:
                status = "size-mismatch"
        if args.installed and not installed:
            continue
        rows.append(
            {
                "key": key,
                "default": key == models.DEFAULT_MODEL,
                "quant": entry["quant"],
                "filename": entry["filename"],
                "size_bytes": entry["size"],
                "size_gib": round(entry["size"] / (1024 ** 3), 2),
                "approx_bpw": entry["approx_bpw"],
                "min_memory_gib": entry["min_memory_gib"],
                "verified_inference": entry["verified_inference"],
                "sha256": entry["sha256"],
                "repo": entry["repo"],
                "path": str(path),
                "installed": installed,
                "status": status,
                "notes": entry["notes"],
            }
        )
    if args.json:
        _print_json({"models_dir": str(paths["models"]), "models": rows})
        return EXIT_OK
    print(f"Models directory: {paths['models']}")
    print(
        f"{'KEY':<8} {'QUANT':<7} {'SIZE':>8} {'MIN RAM':>8} {'TESTED':<7} {'LOCAL':<10} NOTES"
    )
    for row in rows:
        marker = "*" if row["default"] else " "
        print(
            f"{marker}{row['key']:<7} {row['quant']:<7} "
            f"{row['size_gib']:>6.2f}G {str(row['min_memory_gib']) + ' GiB':>8} "
            f"{'yes' if row['verified_inference'] else 'no':<7} {row['status']:<10} {row['notes']}"
        )
    print("* default quantisation. Only inference-tested formats are marked 'yes'.")
    return EXIT_OK


def cmd_download(args) -> int:
    paths = models.paths_for(env=os.environ)
    if args.all:
        keys = list(models.MODEL_REGISTRY)
    elif args.models:
        keys = [_normalise_model_key(value) for value in args.models]
        keys = list(dict.fromkeys(keys))
    else:
        try:
            stored = models.load_stored_config(paths)
        except models.ModelError as exc:
            raise CLIError(str(exc)) from exc
        env_config = models.effective_config(paths, env=os.environ, stored=stored)
        keys = [env_config["model"]]

    results = []
    for key in keys:
        entry = models.MODEL_REGISTRY[key]
        state = {"text": "", "tty": sys.stderr.isatty()}

        def progress(downloaded: int, total: int, *, state=state) -> None:
            if total <= 0:
                return
            fraction = downloaded / total
            line = (
                f"Downloading {key} ({entry['quant']}): "
                f"{downloaded / (1024 ** 3):.2f}/{total / (1024 ** 3):.2f} GiB "
                f"({fraction * 100:.1f}%)"
            )
            if state["tty"]:
                sys.stderr.write("\r" + line.ljust(state["text"]))
                state["text"] = line
                sys.stderr.flush()
            elif fraction >= 0.25 and not state.get("quarter"):
                state["quarter"] = True
                sys.stderr.write(line + "\n")
                sys.stderr.flush()

        try:
            result = models.download_model(
                entry,
                paths,
                force=args.force,
                progress=progress,
            )
        except (models.ModelError, models.VerificationError) as exc:
            if state["tty"] and state["text"]:
                sys.stderr.write("\n")
            raise VerificationCLIError(str(exc)) from exc
        if state["tty"] and state["text"]:
            sys.stderr.write("\n")
        results.append(
            {
                "key": key,
                "quant": entry["quant"],
                "path": result["path"],
                "size": result["size"],
                "sha256": result["sha256"],
                "downloaded": result.get("downloaded", False),
                "verified": True,
            }
        )
        if not args.json:
            action = "Downloaded and verified" if result.get("downloaded") else "Verified existing"
            print(f"{action}: {result['path']}")
            print(f"  SHA-256: {result['sha256']}")
    if args.json:
        _print_json({"models": results})
    return EXIT_OK


def cmd_verify(args) -> int:
    paths = models.paths_for(env=os.environ)
    try:
        if args.model_path:
            path = Path(args.model_path).expanduser()
            if not path.is_file():
                raise VerificationCLIError(f"Model file not found: {path}")
            expected_sha = args.sha256
            expected_size = None
            entry = None
            if path.name in {item["filename"] for item in models.MODEL_REGISTRY.values()}:
                for candidate in models.MODEL_REGISTRY.values():
                    if candidate["filename"] == path.name:
                        entry = candidate
                        break
                if expected_sha is None:
                    expected_sha = entry["sha256"]
                expected_size = entry["size"]
            result = models.verify_model_file(
                path,
                expected_sha256=expected_sha,
                expected_size=expected_size,
                expected_arch=models.MUSE_ARCHITECTURE,
                full_hash=True,
            )
            payload = {
                "ok": True,
                "kind": "local",
                "path": result["path"],
                "size": result["size"],
                "sha256": result["sha256"],
                "expected_sha256": expected_sha,
                "architecture": result["metadata"].get("architecture"),
                "quant": entry["quant"] if entry else None,
                "cached": False,
            }
        else:
            stored = models.load_stored_config(paths)
            config = _effective(paths, args, overrides={"model": args.model} if args.model else None)
            del stored
            if config.get("model_path") and args.model is None:
                path = Path(config["model_path"]).expanduser()
                result = models.verify_model_file(
                    path,
                    expected_sha256=args.sha256,
                    expected_arch=models.MUSE_ARCHITECTURE,
                    full_hash=True,
                )
                payload = {
                    "ok": True,
                    "kind": "local",
                    "path": result["path"],
                    "size": result["size"],
                    "sha256": result["sha256"],
                    "expected_sha256": args.sha256,
                    "architecture": result["metadata"].get("architecture"),
                    "quant": None,
                    "cached": False,
                }
            else:
                key = _normalise_model_key(config["model"])
                entry = models.MODEL_REGISTRY[key]
                path = models.resolve_managed_path(entry, paths)
                result = models.verify_managed_model(
                    path,
                    entry,
                    full_hash=args.full or args.sha256 is not None,
                )
                if args.sha256 is not None and result["sha256"] != args.sha256:
                    raise models.VerificationError(
                        f"SHA-256 mismatch: expected {args.sha256}, actual {result['sha256']}"
                    )
                payload = {
                    "ok": True,
                    "kind": "registry",
                    "key": key,
                    "path": result["path"],
                    "size": result["size"],
                    "sha256": result["sha256"],
                    "expected_sha256": entry["sha256"],
                    "architecture": result["metadata"].get("architecture"),
                    "quant": entry["quant"],
                    "cached": result.get("cached", False),
                }
    except models.VerificationError as exc:
        raise VerificationCLIError(str(exc)) from exc
    except models.ModelError as exc:
        raise CLIError(str(exc)) from exc
    if args.json:
        _print_json(payload)
    else:
        print(f"OK: {payload['path']}")
        print(f"  Size: {payload['size']} bytes")
        print(f"  SHA-256: {payload['sha256']}")
        print(f"  Architecture: {payload['architecture']}")
        print(f"  Quantisation: {payload['quant'] or 'local/custom'}")
        print(f"  Hash source: {'verified checksum sidecar (cached)' if payload['cached'] else 'computed now'}")
    return EXIT_OK


def _runtime_report(config: dict, paths: dict[str, Path]) -> dict:
    root = plat.package_root()
    report = {
        "found": False,
        "path": None,
        "source": None,
        "variant": None,
        "variant_description": None,
        "version": None,
        "build": None,
        "commit": None,
        "ok": False,
        "error": None,
        "expected_version": plat.LLAMA_CPP_VERSION,
        "version_matches": False,
    }
    try:
        binary, source = plat.discover_server_binary(
            config=config,
            env=os.environ,
            root=root,
            home=paths["home"],
        )
    except plat.PlatformError as exc:
        report["error"] = str(exc)
        return report
    if binary is None:
        return report
    version = plat.server_version(binary)
    variant_name = None
    try:
        key = plat.platform_key()
        runtime_root = plat.runtime_root_for_binary(Path(binary))
        if runtime_root is not None:
            variants = ojp_cpu.runtime_variants(runtime_root, key)
            for name, spec in variants.items():
                if Path(spec["path"]).resolve() == Path(binary).resolve():
                    variant_name = name
                    break
            if variant_name is None and len(variants) == 1:
                variant_name = next(iter(variants))
    except Exception:
        variant_name = None
    report.update(
        {
            "found": True,
            "path": str(binary),
            "source": source,
            "variant": variant_name,
            "variant_description": (
                ojp_cpu.variant_description(variant_name) if variant_name else None
            ),
            "version": version.get("version"),
            "build": version.get("build"),
            "commit": version.get("commit"),
            "ok": bool(version.get("ok")),
            "error": version.get("error"),
            "version_matches": version.get("version") == plat.LLAMA_CPP_VERSION,
        }
    )
    return report


def _model_report(config: dict, paths: dict[str, Path]) -> dict:
    info = models.selected_model_info(config, paths)
    path = info["path"]
    report = {
        "kind": info["kind"],
        "quant": info.get("quant"),
        "registry_key": info.get("key"),
        "path": str(path),
        "exists": path.is_file(),
        "size": None,
        "size_matches": None,
        "architecture": None,
        "error": None,
        "qualified": False,
    }
    if not path.is_file():
        return report
    try:
        stat = path.stat()
        report["size"] = stat.st_size
        if info["kind"] == "registry":
            report["size_matches"] = stat.st_size == info["entry"]["size"]
            if not report["size_matches"]:
                report["error"] = (
                    f"Expected {info['entry']['size']} bytes, found {stat.st_size}"
                )
                return report
        gguf = models.read_gguf_info(path)
        report["architecture"] = gguf.get("architecture")
        if report["architecture"] != models.MUSE_ARCHITECTURE:
            report["error"] = (
                f"Unexpected architecture {report['architecture']!r}; "
                f"expected {models.MUSE_ARCHITECTURE!r}"
            )
            return report
        report["qualified"] = True
    except (OSError, models.ModelError, models.GGUFError) as exc:
        report["error"] = str(exc)
    return report


def _config_report(paths: dict[str, Path], config: dict | None, error: str | None) -> dict:
    stored = {}
    if paths["config"].is_file():
        try:
            stored = models.load_stored_config(paths)
        except models.ModelError as exc:
            error = error or str(exc)
    return {
        "config_path": str(paths["config"]),
        "exists": paths["config"].is_file(),
        "stored": stored,
        "effective": config,
        "error": error,
    }


def _fast_path_selftest() -> dict:
    try:
        routed = route_request("Calculate 4 multiplied by 7. Return only the number.")
        ok = bool(routed and routed.get("answer") == "28")
        return {"ok": ok, "detail": routed}
    except Exception as exc:  # pragma: no cover - defensive
        return {"ok": False, "detail": str(exc)}


def cmd_doctor(args) -> int:
    env = os.environ
    paths = models.paths_for(env=env)
    config = None
    config_error = None
    try:
        stored = models.load_stored_config(paths)
        config = models.effective_config(paths, env=env, stored=stored)
    except models.ModelError as exc:
        config_error = str(exc)
        try:
            config = dict(models.DEFAULT_CONFIG)
        except Exception:
            config = {}

    checks: list[dict] = []

    def add(name: str, status: str, detail: str) -> None:
        checks.append({"name": name, "status": status, "detail": detail})

    platform_info = plat.platform_report()
    if platform_info.get("platform_key"):
        add("platform", "ok", plat.PLATFORM_DESCRIPTIONS[platform_info["platform_key"]])
    else:
        add("platform", "fail", platform_info.get("platform_error", "Unsupported platform"))

    cpu_info = platform_info.get("cpu") or ojp_cpu.detect_cpu_features()
    add("cpu", "ok", ojp_cpu.describe_cpu(cpu_info))

    if sys.version_info >= (3, 10):
        add("python", "ok", platform_info["python"])
        if sys.version_info[:2] != (3, 12):
            add("python-verified", "warn", "Python 3.12 is the verified runtime version")
    else:
        add("python", "fail", f"Python {platform_info['python']} is too old; 3.10+ required")

    root = plat.package_root()
    template_default = root / "configs" / "ojp-chat-template.jinja"
    prompt_default = root / "configs" / "system-prompt.txt"
    if template_default.is_file() and prompt_default.is_file():
        add("templates", "ok", f"{template_default.parent}")
    else:
        add("templates", "fail", f"Missing configs under {root / 'configs'}")

    if config_error:
        add("config", "fail", config_error)
    else:
        add("config", "ok", f"{paths['config']} ({'present' if paths['config'].is_file() else 'defaults'})")

    try:
        with tempfile.TemporaryDirectory(prefix="ojp-unicode-") as temp_dir:
            unicode_dir = Path(temp_dir) / "OJP Ünicode 模型 日本語 العربية"
            unicode_dir.mkdir()
            probe = unicode_dir / "path-probe.txt"
            probe.write_text("ok", encoding="utf-8")
            if probe.read_text(encoding="utf-8") != "ok":
                raise OSError("Unicode path probe returned unexpected content")
        add("filesystem-unicode", "ok", "Unicode paths, spaces and non-ASCII filenames supported")
    except OSError as exc:
        add("filesystem-unicode", "fail", f"Unicode path probe failed: {exc}")

    runtime = _runtime_report(config or {}, paths)
    if not runtime["found"]:
        add(
            "runtime",
            "fail",
            runtime.get("error")
            or "llama-server not found; extract the platform runtime archive or set OJP_LLAMA_SERVER",
        )
    elif not runtime["ok"]:
        add("runtime", "fail", runtime.get("error") or f"llama-server failed at {runtime['path']}")
    else:
        variant_note = (
            f", variant {runtime['variant']}" if runtime.get("variant") else ""
        )
        add(
            "runtime",
            "ok",
            f"{runtime['path']} ({runtime['source']}{variant_note}, "
            f"version {runtime['version']}, build {runtime['build']}, "
            f"commit {runtime['commit']})",
        )
        if not runtime["version_matches"]:
            add(
                "runtime-version",
                "warn",
                f"Verified release pins llama.cpp {plat.LLAMA_CPP_VERSION}; "
                f"found {runtime['version']}. Continuing is allowed but unverified.",
            )

    model = _model_report(config or {}, paths)
    if not model["exists"]:
        if model["kind"] == "local":
            add("model", "fail", f"Configured local model not found: {model['path']}")
        else:
            add(
                "model",
                "fail" if args.require_model else "warn",
                f"{model['quant']} not downloaded; run 'ojp-model download {model['registry_key']}'",
            )
    elif model["error"]:
        add("model", "fail", model["error"])
    else:
        status = "ok"
        detail = (
            f"{model['path']} ({model['quant'] or 'local'}, "
            f"{model['size']} bytes, architecture {model['architecture']})"
        )
        add("model", status, detail)
        if model["kind"] == "registry":
            sidecar = models.sidecar_path(Path(model["path"]))
            entry = models.MODEL_REGISTRY[model["registry_key"]]
            if not models._load_valid_sidecar(Path(model["path"]), entry["sha256"]):
                add(
                    "model-verification",
                    "warn",
                    "No cached verified checksum yet; run 'ojp-model verify' to validate SHA-256",
                )

    probe_binary = runtime.get("path") if runtime.get("ok") else None
    gpu_info = ojp_gpu.detect_gpus(probe_binary)
    add("gpu", "ok", ojp_gpu.gpu_summary(gpu_info))

    fast = _fast_path_selftest()
    add("fast-path", "ok" if fast["ok"] else "fail", f"Calculate 4 * 7 -> {fast['detail']}")

    report = {
        "version": plat.OJP_VERSION,
        "tag": plat.OJP_TAG,
        "platform": platform_info,
        "cpu": cpu_info,
        "gpu": gpu_info,
        "paths": {key: str(value) for key, value in paths.items()},
        "config": _config_report(paths, config, config_error),
        "runtime": runtime,
        "model": model,
        "checks": checks,
        "ok": not any(check["status"] == "fail" for check in checks),
        "warnings": sum(1 for check in checks if check["status"] == "warn"),
    }
    if args.json:
        _print_json(report)
    else:
        print(f"OJP Model {plat.OJP_VERSION} doctor")
        for check in checks:
            marker = {"ok": "[ok]", "warn": "[warn]", "fail": "[fail]"}[check["status"]]
            print(f"{marker:>7} {check['name']}: {check['detail']}")
        print(f"Overall: {'OK' if report['ok'] else 'FAILED'} ({report['warnings']} warning(s))")
    return EXIT_OK if report["ok"] else 1


def cmd_smoke(args) -> int:
    results: list[dict] = []

    def record(name: str, ok: bool, detail) -> None:
        results.append({"name": name, "ok": bool(ok), "detail": detail})

    try:
        routed = route_request("Calculate 4 multiplied by 7. Return only the number.")
        record("compute-route-calculate", bool(routed and routed.get("answer") == "28"), routed)
        routed = route_request("Reverse abc. Return only the result.")
        record("compute-route-reverse", bool(routed and routed.get("answer") == "cba"), routed)
        tool = execute_tool("calculate", {"expression": "17 * 23"})
        record("registry-calculate", bool(tool.get("ok") and tool.get("result") == 391), tool)
        reverse = execute_tool("reverse_string", {"text": "OJP"})
        record("registry-reverse", bool(reverse.get("ok") and reverse.get("result") == "PJO"), reverse)
        policy_on = select_tools("Calculate 2 * 3", "auto")
        record("tool-policy-enable", bool(policy_on["enabled"]), policy_on)
        policy_off = select_tools("Explain how MAPE-K works", "auto")
        record("tool-policy-disable", not policy_off["enabled"], policy_off)
        reasoning = select_reasoning("What is your model name?", "auto")
        record("reasoning-policy", reasoning["effort"] == "high", reasoning)
        parsed = parse_generation("to=user<|message|>OK<|eot|>")
        record("atem-parse", parsed.get("answer") == "OK" and not parsed.get("calls"), parsed)
    except Exception as exc:
        record("deterministic-self-test", False, str(exc))

    if not args.skip_runtime:
        paths = models.paths_for(env=os.environ)
        config = None
        try:
            stored = models.load_stored_config(paths)
            config = models.effective_config(paths, env=os.environ, stored=stored)
        except models.ModelError as exc:
            record("config", False, str(exc))
        if config is not None:
            runtime = _runtime_report(config, paths)
            if not runtime["found"]:
                record("runtime-found", False, runtime.get("error") or "llama-server not found")
            elif not runtime["ok"]:
                record("runtime-version", False, runtime.get("error"))
            else:
                record(
                    "runtime-version",
                    True,
                    f"{runtime['version']} build {runtime['build']} commit {runtime['commit']}",
                )

    if args.run_model:
        config, paths = _load_config_and_paths(args)
        result = _run_ask(
            "Say OK.",
            config=config,
            paths=paths,
            args=args,
        )
        answer = (result.get("answer") or "").strip()
        record(
            "run-model",
            bool(answer),
            {
                "answer": answer,
                "finish_reason": result.get("finish_reason"),
                "elapsed_seconds": result.get("elapsed_seconds"),
            },
        )

    ok = all(item["ok"] for item in results)
    if args.json:
        _print_json({"ok": ok, "results": results})
    else:
        for item in results:
            print(f"[{'ok' if item['ok'] else 'fail'}] {item['name']}: {item['detail']}")
        print(f"Smoke checks: {sum(1 for item in results if item['ok'])}/{len(results)} passed")
    return EXIT_OK if ok else 1


def cmd_benchmark(args) -> int:
    config, paths = _load_config_and_paths(args)
    config = dict(config)
    config["tool_policy"] = "never"
    config["fast_path"] = False
    config["reasoning"] = args.reasoning or "low"
    if args.max_tokens is not None:
        config["max_tokens"] = args.max_tokens
    model_info = _validate_selected_model(config, paths)
    binary, source = _resolve_runtime(config, paths)
    version = plat.server_version(binary)
    server = _make_server(
        config=config,
        paths=paths,
        model_path=Path(model_info["path"]),
        binary=binary,
        args=args,
    )
    system_prompt = _system_prompt(args)
    runs = []
    try:
        server.start()
        for index in range(args.runs):
            prompt = args.prompt
            started = time.perf_counter()
            turn = _agent_turn(
                server,
                [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt},
                ],
                config=config,
                effort=select_reasoning(prompt, config["reasoning"])["effort"],
                tools_enabled=False,
            )
            elapsed = time.perf_counter() - started
            usage = turn.get("usage", {})
            timings = turn.get("timings", {})
            completion_tokens = usage.get("completion_tokens") or timings.get("predicted_n") or 0
            prompt_tokens = usage.get("prompt_tokens") or timings.get("prompt_n") or 0
            runs.append(
                {
                    "run": index + 1,
                    "elapsed_seconds": round(elapsed, 3),
                    "prompt_tokens": prompt_tokens,
                    "completion_tokens": completion_tokens,
                    "tokens_per_second": round(completion_tokens / elapsed, 2)
                    if elapsed > 0 and completion_tokens
                    else None,
                    "server_timings": timings,
                    "finish_reason": turn.get("finish_reason"),
                    "answer": turn.get("answer"),
                }
            )
    finally:
        server.stop()
    report = {
        "version": plat.OJP_VERSION,
        "platform": plat.platform_report(),
        "host": {
            "system": std_platform.system(),
            "machine": std_platform.machine(),
        },
        "model": model_info,
        "runtime": {
            "path": str(binary),
            "source": source,
            "version": version.get("version"),
            "build": version.get("build"),
            "commit": version.get("commit"),
        },
        "settings": {
            "profile": config.get("profile"),
            "ctx_size": config["ctx_size"],
            "max_tokens": config["max_tokens"],
            "batch_size": config.get("batch_size"),
            "ubatch_size": config.get("ubatch_size"),
            "cache_type_k": config.get("cache_type_k"),
            "cache_type_v": config.get("cache_type_v"),
            "gpu_layers": config["gpu_layers"],
            "backend": config.get("backend"),
            "cpu_variant": config.get("cpu_variant"),
            "threads": config["threads"],
            "mmap": config.get("mmap"),
            "mlock": config.get("mlock"),
            "temperature": config["temperature"],
            "seed": config["seed"],
            "reasoning": config["reasoning"],
            "prompt": args.prompt,
        },
        "load_seconds": round(server.load_seconds or 0.0, 3),
        "runs": runs,
    }
    if args.output:
        output = Path(args.output).expanduser()
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    if args.json:
        _print_json(report)
    else:
        print(f"Model: {model_info.get('quant') or model_info['path']}")
        print(f"Load seconds: {report['load_seconds']}")
        for run in runs:
            print(
                f"Run {run['run']}: {run['completion_tokens']} completion tokens in "
                f"{run['elapsed_seconds']}s ({run['tokens_per_second']} tok/s), "
                f"finish_reason={run['finish_reason']}"
            )
        if args.output:
            print(f"Report written to {args.output}")
    return EXIT_OK


def cmd_config(args) -> int:
    paths = models.paths_for(env=os.environ)
    action = args.config_action
    if action in (None, "show"):
        try:
            stored = models.load_stored_config(paths)
            config = models.effective_config(paths, env=os.environ, stored=stored)
        except models.ModelError as exc:
            raise CLIError(str(exc)) from exc
        payload = {
            "config_path": str(paths["config"]),
            "stored": stored,
            "effective": config,
            "paths": {key: str(value) for key, value in paths.items()},
            "environment_overrides": {
                name: os.environ[name]
                for name in models.ENV_CONFIG_MAP
                if name in os.environ and os.environ[name] != ""
            },
        }
        if args.json:
            _print_json(payload)
        else:
            print(f"Config file: {paths['config']}")
            for key in models.CONFIG_KEYS:
                marker = "*" if key in stored else " "
                print(f"{marker} {key} = {json.dumps(config.get(key))}")
            print("(* persisted in config.json; environment variables override config, CLI flags override both)")
        return EXIT_OK
    if action == "path":
        print(paths["config"])
        return EXIT_OK
    if action == "list":
        for key in models.CONFIG_KEYS:
            print(f"{key}={json.dumps(models.DEFAULT_CONFIG[key])}")
        return EXIT_OK
    try:
        stored = models.load_stored_config(paths)
    except models.ModelError as exc:
        raise CLIError(str(exc)) from exc
    if action == "get":
        if args.key not in models.DEFAULT_CONFIG:
            raise CLIError(
                f"Unknown configuration key: {args.key}. Valid keys: {', '.join(models.CONFIG_KEYS)}"
            )
        config = models.effective_config(paths, env=os.environ, stored=stored)
        value = config[args.key]
        if args.json:
            _print_json({"key": args.key, "value": value})
        else:
            print(json.dumps(value) if not isinstance(value, str) else value)
        return EXIT_OK
    if action == "set":
        key, raw = args.key, args.value
        try:
            value = models.parse_config_value(key, raw)
        except models.ModelError as exc:
            raise CLIError(str(exc)) from exc
        stored[key] = value
        try:
            models.save_stored_config(paths, stored)
        except (models.ModelError, OSError) as exc:
            raise CLIError(str(exc)) from exc
        print(f"{key} = {json.dumps(value)}")
        return EXIT_OK
    if action == "unset":
        key = args.key
        if key not in models.DEFAULT_CONFIG:
            raise CLIError(f"Unknown configuration key: {key}")
        if key in stored:
            del stored[key]
            try:
                models.save_stored_config(paths, stored)
            except (models.ModelError, OSError) as exc:
                raise CLIError(str(exc)) from exc
            print(f"Unset {key}")
        else:
            print(f"{key} was not set in {paths['config']}")
        return EXIT_OK
    raise CLIError(f"Unknown config action: {action}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ojp-model",
        description="OJP Model cross-platform local inference CLI (llama.cpp/GGUF)",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"OJP Model {plat.OJP_VERSION} ({plat.OJP_TAG})",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_ask = sub.add_parser("ask", help="Ask one question and print the answer")
    p_ask.add_argument("prompt", nargs="?", help="Question text, '-' or omitted to read stdin")
    _add_config_overrides(p_ask)
    _add_runtime_options(p_ask)
    p_ask.set_defaults(func=cmd_ask)

    p_chat = sub.add_parser("chat", help="Start an interactive chat session")
    _add_config_overrides(p_chat)
    _add_runtime_options(p_chat)
    p_chat.set_defaults(func=cmd_chat)

    p_models = sub.add_parser("models", help="List pinned model quantisations")
    p_models.add_argument("--installed", action="store_true", help="Show only local files")
    p_models.add_argument("--json", action="store_true")
    p_models.set_defaults(func=cmd_models)

    p_download = sub.add_parser("download", help="Download and verify GGUF weights")
    p_download.add_argument("models", nargs="*", help="Model key(s); default configured model")
    p_download.add_argument("--all", action="store_true", help="Download every pinned quantisation")
    p_download.add_argument("--force", action="store_true", help="Replace an existing file")
    p_download.add_argument("--json", action="store_true")
    p_download.set_defaults(func=cmd_download)

    p_verify = sub.add_parser("verify", help="Verify model format, size and SHA-256")
    p_verify.add_argument("model", nargs="?", help="Registry model key (default configured model)")
    p_verify.add_argument("--model-path", help="Verify a local GGUF path")
    p_verify.add_argument("--sha256", help="Expected SHA-256 hex digest")
    p_verify.add_argument("--full", action="store_true", help="Force a full SHA-256 recomputation")
    p_verify.add_argument("--json", action="store_true")
    p_verify.set_defaults(func=cmd_verify)

    p_doctor = sub.add_parser("doctor", help="Check platform, runtime, configuration and model")
    p_doctor.add_argument("--json", action="store_true")
    p_doctor.add_argument("--require-model", action="store_true")
    p_doctor.set_defaults(func=cmd_doctor)

    p_smoke = sub.add_parser("smoke", help="Run deterministic and runtime smoke checks")
    p_smoke.add_argument("--skip-runtime", action="store_true", help="Do not require llama-server")
    p_smoke.add_argument("--run-model", action="store_true", help="Run a short live model prompt")
    p_smoke.add_argument("--json", action="store_true")
    _add_config_overrides(p_smoke)
    p_smoke.add_argument("--chat-template")
    p_smoke.add_argument("--system-prompt")
    p_smoke.set_defaults(func=cmd_smoke)

    p_bench = sub.add_parser("benchmark", help="Run a small local inference benchmark")
    p_bench.add_argument("--prompt", default="Explain in one short paragraph why verified software builds matter.")
    p_bench.add_argument("--runs", type=int, default=1)
    p_bench.add_argument("--output", help="Write the JSON report to this file")
    p_bench.add_argument("--json", action="store_true")
    p_bench.add_argument("--chat-template")
    p_bench.add_argument("--system-prompt")
    _add_config_overrides(p_bench)
    p_bench.set_defaults(func=cmd_benchmark)

    p_config = sub.add_parser("config", help="Show or edit persistent configuration")
    config_sub = p_config.add_subparsers(dest="config_action")
    c_show = config_sub.add_parser("show", help="Show effective configuration")
    c_show.add_argument("--json", action="store_true")
    c_show.set_defaults(func=cmd_config, key=None, value=None)
    c_path = config_sub.add_parser("path", help="Print config file path")
    c_path.set_defaults(func=cmd_config, key=None, value=None, json=False)
    c_list = config_sub.add_parser("list", help="List configuration keys and defaults")
    c_list.set_defaults(func=cmd_config, key=None, value=None, json=False)
    c_get = config_sub.add_parser("get", help="Get an effective configuration value")
    c_get.add_argument("key")
    c_get.add_argument("--json", action="store_true")
    c_get.set_defaults(func=cmd_config, value=None)
    c_set = config_sub.add_parser("set", help="Set and persist a configuration value")
    c_set.add_argument("key")
    c_set.add_argument("value")
    c_set.set_defaults(func=cmd_config, json=False)
    c_unset = config_sub.add_parser("unset", help="Remove a persisted configuration value")
    c_unset.add_argument("key")
    c_unset.set_defaults(func=cmd_config, value=None, json=False)
    p_config.set_defaults(func=cmd_config, config_action=None, json=False, key=None, value=None)

    return parser


def _configure_output() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except (OSError, ValueError):
                pass


def main(argv: list[str] | None = None) -> int:
    _configure_output()
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except models.VerificationError as exc:
        return _error(str(exc), EXIT_VERIFY)
    except CLIError as exc:
        return _error(str(exc), exc.exit_code)
    except models.ModelError as exc:
        return _error(str(exc), EXIT_ERROR)
    except plat.PlatformError as exc:
        return _error(str(exc), EXIT_BACKEND)
    except backend.BackendError as exc:
        return _error(str(exc), EXIT_BACKEND)
    except BrokenPipeError:
        return EXIT_OK
    except KeyboardInterrupt:
        return _error("Interrupted", EXIT_INTERRUPTED)


if __name__ == "__main__":
    raise SystemExit(main())
