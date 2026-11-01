"""GPUs of the machine running the API, from sysfs, the pci.ids database and nvidia-smi."""

import dataclasses
import functools
import re
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

GpuKind = Literal["integrated", "discrete", "unknown"]
DRM_ROOT = Path("/sys/class/drm")
PCI_IDS_PATHS: tuple[Path, ...] = (
    Path("/usr/share/hwdata/pci.ids"),
    Path("/usr/share/misc/pci.ids"),
)
VENDOR_SHORT = {"8086": "Intel", "10de": "NVIDIA", "1002": "AMD"}
AMD_DISCRETE_VRAM = 2 * 2**30  # an AMD GPU with less dedicated VRAM is an APU (integrated)
NVIDIA_SMI_QUERY = (
    "--query-gpu=pci.bus_id,name,memory.total,memory.used,utilization.gpu",
    "--format=csv,noheader,nounits",
)
_CARD = re.compile(r"card(\d+)")
_BRACKETED = re.compile(r"\[(.+)\]\s*$")
_MIB = 2**20


@dataclass(frozen=True)
class Gpu:
    """One GPU: memory in bytes, utilization as a fraction in [0, 1]; None when not reported."""

    name: str
    vendor: str
    kind: GpuKind
    pci_address: str  # "0000:00:02.0"
    memory_total: int | None
    memory_used: int | None
    utilization: float | None


@functools.lru_cache(maxsize=64)
def pci_device_name(
    vendor_id: str, device_id: str, paths: tuple[Path, ...] = PCI_IDS_PATHS
) -> tuple[str, str] | None:
    """``(vendor name, device name)`` from the first readable pci.ids file, or None.

    Ids are 4 lowercase hex digits without ``0x``. A vendor line is ``"8086  Intel Corporation"``
    (no indent); its device lines follow, indented by one tab:
    ``"\\t9a49  TigerLake-LP GT2 [Iris Xe Graphics]"``.
    """
    for path in paths:
        try:
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        vendor_name: str | None = None
        for line in lines:
            if not line or line.startswith("#"):
                continue
            if not line.startswith("\t"):
                if vendor_name is not None:
                    break  # the vendor's block ended without the device
                if line.startswith(vendor_id + "  "):
                    vendor_name = line[len(vendor_id) :].strip()
            elif vendor_name is not None and not line.startswith("\t\t"):
                if line[1:].startswith(device_id + "  "):
                    return vendor_name, line[1 + len(device_id) :].strip()
        return None
    return None


def short_gpu_name(vendor: str, device_name: str | None, device_id: str) -> str:
    """Display name: the vendor plus the bracketed part of the device name, else the whole
    device name; ``"<vendor> GPU <device_id>"`` without one.

    ``("Intel", "TigerLake-LP GT2 [Iris Xe Graphics]", "9a49")`` -> ``"Intel Iris Xe Graphics"``.
    """
    if not device_name:
        return f"{vendor} GPU {device_id}"
    match = _BRACKETED.search(device_name)
    return f"{vendor} {match.group(1) if match else device_name}"


def _number(text: str) -> float | None:
    """The number in ``text``, None for ``[N/A]`` or anything else that is not one."""
    try:
        return float(text)
    except ValueError:
        return None


def parse_nvidia_smi(text: str) -> dict[str, tuple[str, int | None, int | None, float | None]]:
    """Rows of ``nvidia-smi`` (``NVIDIA_SMI_QUERY``) keyed by PCI address.

    The address is lowercased and its domain cut to 4 hex digits (``"00000000:01:00.0"`` ->
    ``"0000:01:00.0"``). Values: name, memory total and used in bytes (MiB x 2**20), and
    utilization / 100. A field reading ``[N/A]`` or not a number is None. Blank lines are skipped.
    """
    rows: dict[str, tuple[str, int | None, int | None, float | None]] = {}
    for line in text.splitlines():
        fields = [field.strip() for field in line.split(",")]
        if len(fields) != 5 or not fields[0]:
            continue
        domain, _, rest = fields[0].lower().partition(":")
        total, used, busy = (_number(field) for field in fields[2:])
        rows[f"{domain[-4:]}:{rest}"] = (
            fields[1],
            None if total is None else int(total * _MIB),
            None if used is None else int(used * _MIB),
            None if busy is None else busy / 100,
        )
    return rows


def nvidia_smi_output() -> str | None:
    """stdout of ``nvidia-smi`` with ``NVIDIA_SMI_QUERY`` (2 s timeout), or None when it is
    missing or fails."""
    try:
        done = subprocess.run(
            ["nvidia-smi", *NVIDIA_SMI_QUERY],
            capture_output=True,
            text=True,
            timeout=2,
            check=False,
        )
    except OSError, subprocess.SubprocessError, ValueError:
        return None
    return done.stdout if done.returncode == 0 else None


def _read_text(path: Path) -> str | None:
    """Stripped text of ``path``, None when it cannot be read."""
    try:
        return path.read_text().strip()
    except OSError, ValueError:
        return None


def _read_int(path: Path, base: int = 10) -> int | None:
    """Integer in the file ``path``, None when it cannot be read or parsed."""
    text = _read_text(path)
    if text is None:
        return None
    try:
        return int(text, base)
    except ValueError:
        return None


def _drm_cards(drm_root: Path) -> list[Path]:
    """PCI folders of the ``card<N>`` entries of ``drm_root`` in card order, one per address."""
    try:
        entries = [
            (int(m.group(1)), p) for p in drm_root.iterdir() if (m := _CARD.fullmatch(p.name))
        ]
    except OSError:
        return []
    folders: list[Path] = []
    for _, card in sorted(entries):
        try:
            folder = (card / "device").resolve(strict=True)
        except OSError, RuntimeError:
            continue
        if folder not in folders:
            folders.append(folder)
    return folders


def _read_card(folder: Path, pci_ids: tuple[Path, ...]) -> Gpu | None:
    """The GPU in the PCI ``folder``, None when its ids cannot be read."""
    vendor_id = _read_text(folder / "vendor")
    device_id = _read_text(folder / "device")
    if vendor_id is None or device_id is None:
        return None
    vendor_id = vendor_id.removeprefix("0x").lower()
    device_id = device_id.removeprefix("0x").lower()
    names = pci_device_name(vendor_id, device_id, pci_ids)
    vendor = VENDOR_SHORT.get(vendor_id) or (names[0] if names else vendor_id)
    total = used = None
    utilization = None
    kind: GpuKind = "unknown"
    if vendor_id == "8086" and folder.name.endswith(":00:02.0"):
        kind = "integrated"
    elif vendor_id == "10de":
        kind = "discrete"
    elif vendor_id == "1002":
        total = _read_int(folder / "mem_info_vram_total")
        used = _read_int(folder / "mem_info_vram_used")
        busy = _read_int(folder / "gpu_busy_percent")
        utilization = None if busy is None else busy / 100
        kind = "discrete" if total is not None and total >= AMD_DISCRETE_VRAM else "integrated"
    return Gpu(
        name=short_gpu_name(vendor, names[1] if names else None, device_id),
        vendor=vendor,
        kind=kind,
        pci_address=folder.name,
        memory_total=total,
        memory_used=used,
        utilization=utilization,
    )


def read_gpus(
    drm_root: Path = DRM_ROOT,
    pci_ids: tuple[Path, ...] = PCI_IDS_PATHS,
    run_nvidia_smi: Callable[[], str | None] = nvidia_smi_output,
) -> list[Gpu]:
    """Every GPU under ``drm_root``, in card order, plus NVIDIA GPUs only ``nvidia-smi`` sees.

    Cards are entries named ``card<N>`` (connectors such as ``card1-eDP-1`` are skipped); each
    resolves ``card<N>/device`` to its PCI folder (name = PCI address), read once per address.
    ``vendor`` and ``device`` files hold ``0x``-prefixed hex ids. Vendor = ``VENDOR_SHORT`` or
    the pci.ids vendor name or the id. Kind: Intel at ``*:00:02.0`` integrated; NVIDIA
    discrete; AMD discrete when ``mem_info_vram_total >= AMD_DISCRETE_VRAM``, else integrated;
    otherwise unknown. AMD fills memory from ``mem_info_vram_total``/``mem_info_vram_used`` and
    utilization from ``gpu_busy_percent`` / 100. ``nvidia-smi`` rows replace name, memory and
    utilization of the NVIDIA card with the same address, and rows with no card are appended
    (vendor NVIDIA, kind discrete). Unreadable files are skipped; a missing ``drm_root`` gives
    only the ``nvidia-smi`` GPUs (or none).
    """
    gpus = [gpu for folder in _drm_cards(drm_root) if (gpu := _read_card(folder, pci_ids))]
    output = run_nvidia_smi()
    rows = parse_nvidia_smi(output) if output else {}
    for index, gpu in enumerate(gpus):
        row = rows.pop(gpu.pci_address, None) if gpu.vendor == "NVIDIA" else None
        if row is not None:
            name, total, used, busy = row
            gpus[index] = dataclasses.replace(
                gpu, name=name, memory_total=total, memory_used=used, utilization=busy
            )
    for address, (name, total, used, busy) in rows.items():
        gpus.append(Gpu(name, "NVIDIA", "discrete", address, total, used, busy))
    return gpus
