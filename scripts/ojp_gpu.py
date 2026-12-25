"""GPU detection and llama.cpp backend selection helpers.

Detection prefers llama.cpp's own ``--list-devices`` output from a runtime
binary because it reflects exactly the devices the backend can use. Vendor CLI
tools (``nvidia-smi``, ``rocm-smi``, ``vulkaninfo``) are also queried for
diagnostics when available. No third-party Python packages are required.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

_DEVICE_LINE = re.compile(
    r"^\s*([A-Za-z0-9_.-]+):\s*(.+?)\s*\((\d+)\s*MiB,\s*(\d+)\s*MiB\s+free\)\s*$"
)


def classify_device_id(device_id: str) -> str:
    upper = device_id.upper()
    if upper.startswith(("MTL", "METAL")):
        return "metal"
    if upper.startswith("CUDA"):
        return "cuda"
    if upper.startswith(("VK", "VULKAN")):
        return "vulkan"
    if upper.startswith(("HIP", "ROC", "ROCM")):
        return "rocm"
    if upper.startswith("SYCL"):
        return "sycl"
    if upper.startswith("BLAS"):
        return "blas"
    if upper.startswith("CPU"):
        return "cpu"
    return "other"


def parse_devices_output(output: str) -> list[dict]:
    devices = []
    for line in (output or "").splitlines():
        match = _DEVICE_LINE.match(line)
        if not match:
            continue
        device_id, name, total_mib, free_mib = match.groups()
        backend = classify_device_id(device_id)
        devices.append(
            {
                "id": device_id,
                "name": name.strip(),
                "total_mib": int(total_mib),
                "free_mib": int(free_mib),
                "backend": backend,
                "accelerator": backend not in ("blas", "cpu", "other"),
            }
        )
    return devices


def probe_devices(binary: Path | str, timeout: float = 15.0) -> dict:
    """Run ``llama-server --list-devices`` and parse available devices."""
    binary_path = Path(binary)
    report = {
        "binary": str(binary_path),
        "ok": False,
        "error": None,
        "raw": "",
        "devices": [],
        "accelerators": [],
        "backends": [],
    }
    try:
        completed = subprocess.run(
            [str(binary_path), "--list-devices"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        report["error"] = str(exc)
        return report
    output = ((completed.stdout or "") + "\n" + (completed.stderr or "")).strip()
    report["raw"] = output
    if completed.returncode != 0:
        report["error"] = f"llama-server --list-devices exited with {completed.returncode}"
        return report
    devices = parse_devices_output(output)
    report["devices"] = devices
    report["accelerators"] = [device for device in devices if device["accelerator"]]
    report["backends"] = sorted({device["backend"] for device in devices})
    report["ok"] = True
    return report


def _run_tool(command: list[str], timeout: float = 5.0) -> str:
    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return ""
    if completed.returncode != 0:
        return ""
    return ((completed.stdout or "") + "\n" + (completed.stderr or "")).strip()


def detect_host_gpu_tools() -> dict:
    """Query common vendor tools without requiring them to be installed."""
    vendors = []
    nvidia_smi = shutil.which("nvidia-smi")
    if nvidia_smi:
        output = _run_tool(
            [
                nvidia_smi,
                "--query-gpu=name,memory.total,driver_version",
                "--format=csv,noheader,nounits",
            ]
        )
        for line in output.splitlines():
            parts = [part.strip() for part in line.split(",")]
            if len(parts) >= 3:
                vendors.append(
                    {
                        "vendor": "nvidia",
                        "backend": "cuda",
                        "name": parts[0],
                        "memory_mib": int(float(parts[1])) if parts[1].replace(".", "", 1).isdigit() else None,
                        "driver": parts[2],
                        "source": "nvidia-smi",
                    }
                )
    rocm_smi = shutil.which("rocm-smi")
    if rocm_smi:
        output = _run_tool([rocm_smi, "--showproductname"])
        if output:
            vendors.append(
                {
                    "vendor": "amd",
                    "backend": "rocm",
                    "name": output.splitlines()[0][:160],
                    "memory_mib": None,
                    "driver": None,
                    "source": "rocm-smi",
                }
            )
    vulkaninfo = shutil.which("vulkaninfo") or shutil.which("vulkaninfoSDK")
    if vulkaninfo:
        output = _run_tool([vulkaninfo, "--summary"])
        names = re.findall(r"deviceName\s*=\s*(.+)", output)
        for name in names[:8]:
            vendors.append(
                {
                    "vendor": "vulkan",
                    "backend": "vulkan",
                    "name": name.strip(),
                    "memory_mib": None,
                    "driver": None,
                    "source": "vulkaninfo",
                }
            )
    if os.name != "nt":
        if Path("/dev/nvidia0").exists() and not any(v["backend"] == "cuda" for v in vendors):
            vendors.append(
                {
                    "vendor": "nvidia",
                    "backend": "cuda",
                    "name": "NVIDIA GPU (/dev/nvidia0)",
                    "memory_mib": None,
                    "driver": None,
                    "source": "/dev/nvidia0",
                }
            )
        if Path("/dev/kfd").exists() and not any(v["backend"] == "rocm" for v in vendors):
            vendors.append(
                {
                    "vendor": "amd",
                    "backend": "rocm",
                    "name": "AMD GPU (/dev/kfd)",
                    "memory_mib": None,
                    "driver": None,
                    "source": "/dev/kfd",
                }
            )
    return {"ok": True, "gpus": vendors, "backends": sorted({v["backend"] for v in vendors})}


def detect_gpus(binary: Path | str | None = None) -> dict:
    """Combine llama.cpp device probing with host vendor-tool detection."""
    probe = probe_devices(binary) if binary is not None else None
    tools = detect_host_gpu_tools()
    backends = set(tools.get("backends", []))
    if probe and probe.get("ok"):
        backends.update(
            device["backend"]
            for device in probe.get("accelerators", [])
            if device.get("backend")
        )
    return {
        "probe": probe,
        "host_tools": tools,
        "backends": sorted(backends),
        "has_accelerator": bool(backends),
    }


def choose_backend(
    requested_backend: str | None,
    *,
    available_variants: dict[str, dict],
    platform_key: str,
    devices: list[dict] | None = None,
) -> str:
    """Choose a backend name (cpu/metal/cuda/vulkan/rocm) for runtime selection."""
    requested = (requested_backend or "auto").strip().lower()
    if requested in ("cpu", "cuda", "vulkan", "metal", "rocm"):
        return requested
    if platform_key == "macos-universal" and any(
        spec.get("backend") == "metal" for spec in available_variants.values()
    ):
        return "metal"
    detected = {d.get("backend") for d in (devices or []) if d.get("accelerator")}
    for backend in ("metal", "cuda", "vulkan", "rocm"):
        if backend in detected and any(
            spec.get("backend") == backend for spec in available_variants.values()
        ):
            return backend
    return "cpu"


def gpu_summary(gpus: dict) -> str:
    accelerators = []
    probe = gpus.get("probe") or {}
    for device in probe.get("accelerators", []) or []:
        accelerators.append(
            f"{device['name']} ({device['backend']}, {device['total_mib']} MiB, {device['free_mib']} MiB free)"
        )
    if not accelerators:
        for gpu in gpus.get("host_tools", {}).get("gpus", []):
            accelerators.append(f"{gpu['name']} ({gpu['backend']})")
    return ", ".join(accelerators) if accelerators else "none detected"
