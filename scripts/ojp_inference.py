import argparse
import json
import re
import time
from pathlib import Path

import mlx.core as mx
from mlx_lm import load, stream_generate
from mlx_lm.sample_utils import make_sampler
from mlx_lm.tuner.lora import LoRALinear

ROOT = Path(__file__).resolve().parents[1]

MODEL = ROOT / "training/checkpoints/muse-glimmer-oqe"

ADAPTERS = {
    "foundation": None,
    "alpha": ROOT / "adapters/ojp-pilot-v0.3.0",
    "beta20": ROOT / "adapters/ojp-beta-v0.3.0-smoke",
    "beta50": ROOT / "adapters/ojp-beta-v0.3.0-step-50",
    "rc1": ROOT / "adapters/ojp-model-v0.3.0-rc1"
}

TEMPLATE = ROOT / "configs/ojp-chat-template.jinja"
SYSTEM = ROOT / "configs/system-prompt.txt"


def parse_response(raw):
    marker = "to=user<|message|>"

    if marker in raw:
        answer = raw.rsplit(marker, 1)[1]

        return re.split(
            r"<\|(?:eom|eot|end|start)\|>",
            answer,
            maxsplit=1
        )[0].strip()

    if any(marker in raw for marker in (
        "to=self",
        "to=user",
        "to=commentary",
        "<|"
    )):
        return ""

    return raw.strip()


def configure_adapter(model, strength):
    count = 0

    for _, module in model.named_modules():

        if isinstance(module, LoRALinear):

            if not hasattr(module, "scale"):
                raise RuntimeError(
                    "Unsupported LoRA scaling implementation"
                )

            module.scale = module.scale * strength
            count += 1

    return count


def load_ojp(variant="rc1", strength=0.25):

    mx.set_default_device(mx.gpu)
    mx.set_cache_limit(256 * 1024 * 1024)

    kwargs = {}

    adapter = ADAPTERS[variant]

    if adapter is not None:
        kwargs["adapter_path"] = str(adapter)

    model, tokenizer = load(
        str(MODEL),
        **kwargs
    )

    if adapter is not None:

        count = configure_adapter(
            model,
            strength
        )

        if count == 0:
            raise RuntimeError(
                "No supported LoRA layers found"
            )

    mx.eval(model.parameters())
    model.eval()

    return model, tokenizer


def ask(
    model,
    tokenizer,
    question,
    reasoning="high",
    max_tokens=2048,
    temperature=0.0
):

    messages = [
        {
            "role": "system",
            "content": SYSTEM.read_text()
        },
        {
            "role": "user",
            "content": question
        }
    ]

    prompt = tokenizer.apply_chat_template(
        messages,
        chat_template=TEMPLATE.read_text(),
        tokenize=False,
        add_generation_prompt=True,
        reasoning_effort=reasoning
    )

    mx.random.seed(42)

    start = time.perf_counter()

    parts = []
    last = None

    for response in stream_generate(
        model,
        tokenizer,
        prompt=prompt,
        max_tokens=max_tokens,
        sampler=make_sampler(temp=temperature)
    ):
        parts.append(response.text)
        last = response

    raw = "".join(parts)
    answer = parse_response(raw)

    finish_reason = getattr(
        last,
        "finish_reason",
        None
    )

    return {
        "answer": answer,
        "raw_response": raw,
        "finish_reason": finish_reason,
        "completed": (
            bool(answer)
            and finish_reason == "stop"
        ),
        "reasoning_effort": reasoning,
        "generation_tokens": getattr(
            last,
            "generation_tokens",
            None
        ),
        "seconds": round(
            time.perf_counter() - start,
            2
        )
    }



def ask_with_tools(
    model,
    tokenizer,
    question,
    reasoning="high",
    max_tokens=2048,
    temperature=0.0
):
    from ojp_compute import route_request

    start = time.perf_counter()

    computed = route_request(question)

    if computed is not None:
        return {
            "answer": computed["answer"],
            "raw_response": None,
            "finish_reason": "stop",
            "completed": True,
            "reasoning_effort": reasoning,
            "generation_tokens": 0,
            "seconds": round(
                time.perf_counter() - start, 6
            ),
            "source": "deterministic_tool",
            "tool": computed["tool"]
        }

    result = ask(
        model,
        tokenizer,
        question,
        reasoning=reasoning,
        max_tokens=max_tokens,
        temperature=temperature
    )

    result["source"] = "language_model"
    result["tool"] = None

    return result


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="OJP Model local inference"
    )

    parser.add_argument("prompt")

    parser.add_argument(
        "--variant",
        choices=list(ADAPTERS),
        default="rc1"
    )

    parser.add_argument(
        "--reasoning",
        choices=["low", "medium", "high", "xhigh"],
        default="high"
    )

    parser.add_argument(
        "--strength",
        type=float,
        default=0.25
    )

    parser.add_argument(
        "--max-tokens",
        type=int,
        default=2048
    )

    parser.add_argument(
        "--temperature",
        type=float,
        default=0.0
    )

    parser.add_argument(
        "--diagnostics",
        action="store_true"
    )

    args = parser.parse_args()

    if not 0.0 <= args.strength <= 1.0:
        parser.error("Strength must be between 0 and 1")

    model, tokenizer = load_ojp(
        args.variant,
        args.strength
    )

    result = ask_with_tools(
        model,
        tokenizer,
        args.prompt,
        reasoning=args.reasoning,
        max_tokens=args.max_tokens,
        temperature=args.temperature
    )

    if args.diagnostics:
        print(json.dumps(result, indent=2))

    elif result["completed"]:
        print(result["answer"])

    else:
        raise SystemExit(
            "Generation did not produce a verified "
            "completed final response."
        )
