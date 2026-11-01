import pytest

from sar_sim.core.gpu import (
    Gpu,
    parse_nvidia_smi,
    pci_device_name,
    read_gpus,
    short_gpu_name,
)

PCI_IDS = (
    "# a comment\n"
    "8086  Intel Corporation\n"
    "\t9a49  TigerLake-LP GT2 [Iris Xe Graphics]\n"
    "\t\t1028 09bf  Some subsystem\n"
    "1002  Advanced Micro Devices, Inc. [AMD/ATI]\n"
    "\t73bf  Navi 21 [Radeon RX 6800/6800 XT / 6900 XT]\n"
    "10de  NVIDIA Corporation\n"
    "\t2504  GA106 [GeForce RTX 3060 Lite Hash Rate]\n"
)
SMI_ROW = "00000000:01:00.0, NVIDIA GeForce RTX 3060, 12288, 1024, 7\n\n"
SMI_EXTRA = "00000000:02:00.0, NVIDIA Tesla T4, 15360, 0, 0\n"
GIB = 2**30


@pytest.fixture(autouse=True)
def _fresh_cache():
    pci_device_name.cache_clear()
    yield
    pci_device_name.cache_clear()


@pytest.fixture
def pci_ids(tmp_path):
    path = tmp_path / "pci.ids"
    path.write_text(PCI_IDS)
    return (path,)


def _card(drm, pci, number, address, vendor, device, **files):
    """A PCI folder and the ``card<N>/device`` symlink to it, as in sysfs."""
    folder = pci / address
    folder.mkdir(parents=True)
    (folder / "vendor").write_text(f"{vendor}\n")
    (folder / "device").write_text(f"{device}\n")
    for name, value in files.items():
        (folder / name).write_text(f"{value}\n")
    card = drm / f"card{number}"
    card.mkdir(parents=True)
    (card / "device").symlink_to(folder)


@pytest.fixture
def drm(tmp_path):
    root = tmp_path / "drm"
    pci = tmp_path / "pci"
    root.mkdir()
    _card(root, pci, 0, "0000:00:02.0", "0x8086", "0x9a49")
    (root / "card0-eDP-1").mkdir()  # a connector, not a card
    _card(
        root,
        pci,
        1,
        "0000:03:00.0",
        "0x1002",
        "0x73bf",
        mem_info_vram_total=17163091968,
        mem_info_vram_used=1073741824,
        gpu_busy_percent=37,
    )
    _card(root, pci, 2, "0000:01:00.0", "0x10de", "0x2504")
    return root


class TestPciDeviceName:
    def test_finds_vendor_and_device(self, pci_ids):
        assert pci_device_name("8086", "9a49", pci_ids) == (
            "Intel Corporation",
            "TigerLake-LP GT2 [Iris Xe Graphics]",
        )
        assert pci_device_name("10de", "2504", pci_ids) == (
            "NVIDIA Corporation",
            "GA106 [GeForce RTX 3060 Lite Hash Rate]",
        )

    def test_unknown_device_or_vendor_is_none(self, pci_ids):
        assert pci_device_name("8086", "ffff", pci_ids) is None
        assert pci_device_name("dead", "9a49", pci_ids) is None

    def test_a_device_of_another_vendor_is_not_matched(self, pci_ids):
        assert pci_device_name("8086", "2504", pci_ids) is None

    def test_missing_file_is_none(self, tmp_path):
        assert pci_device_name("8086", "9a49", (tmp_path / "none.ids",)) is None

    def test_falls_through_to_the_next_readable_file(self, tmp_path, pci_ids):
        paths = (tmp_path / "none.ids", *pci_ids)
        assert pci_device_name("8086", "9a49", paths) is not None


class TestShortGpuName:
    def test_bracketed_part(self):
        name = short_gpu_name("Intel", "TigerLake-LP GT2 [Iris Xe Graphics]", "9a49")
        assert name == "Intel Iris Xe Graphics"

    def test_whole_name_without_brackets(self):
        assert short_gpu_name("Intel", "Some GPU", "1234") == "Intel Some GPU"

    def test_no_device_name(self):
        assert short_gpu_name("Intel", None, "9a49") == "Intel GPU 9a49"


class TestParseNvidiaSmi:
    def test_row(self):
        assert parse_nvidia_smi(SMI_ROW) == {
            "0000:01:00.0": ("NVIDIA GeForce RTX 3060", 12288 * 2**20, 1024 * 2**20, 0.07)
        }

    def test_not_available_is_none(self):
        text = "00000000:01:00.0, NVIDIA GeForce RTX 3060, 12288, 1024, [N/A]\n"
        assert parse_nvidia_smi(text)["0000:01:00.0"][3] is None

    def test_uppercase_address_and_empty_text(self):
        rows = parse_nvidia_smi("00000000:0A:00.0, X, [N/A], [N/A], 1")
        assert rows == {"0000:0a:00.0": ("X", None, None, 0.01)}
        assert parse_nvidia_smi("") == {}


class TestReadGpus:
    def test_every_card_in_order_with_nvidia_smi(self, drm, pci_ids):
        gpus = read_gpus(drm, pci_ids, lambda: SMI_ROW + SMI_EXTRA)
        assert gpus == [
            Gpu("Intel Iris Xe Graphics", "Intel", "integrated", "0000:00:02.0", None, None, None),
            Gpu(
                "AMD Radeon RX 6800/6800 XT / 6900 XT",
                "AMD",
                "discrete",
                "0000:03:00.0",
                17163091968,
                1073741824,
                0.37,
            ),
            Gpu(
                "NVIDIA GeForce RTX 3060",
                "NVIDIA",
                "discrete",
                "0000:01:00.0",
                12288 * 2**20,
                1024 * 2**20,
                0.07,
            ),
            Gpu(
                "NVIDIA Tesla T4",
                "NVIDIA",
                "discrete",
                "0000:02:00.0",
                15360 * 2**20,
                0,
                0.0,
            ),
        ]

    def test_without_nvidia_smi_the_nvidia_card_keeps_its_pci_name(self, drm, pci_ids):
        gpus = read_gpus(drm, pci_ids, lambda: None)
        assert [g.name for g in gpus] == [
            "Intel Iris Xe Graphics",
            "AMD Radeon RX 6800/6800 XT / 6900 XT",
            "NVIDIA GeForce RTX 3060 Lite Hash Rate",
        ]
        assert gpus[2].memory_total is None

    def test_small_amd_vram_is_integrated(self, tmp_path, pci_ids):
        root = tmp_path / "drm"
        root.mkdir()
        _card(
            root,
            tmp_path / "pci",
            0,
            "0000:04:00.0",
            "0x1002",
            "0x73bf",
            mem_info_vram_total=512 * 2**20,
            mem_info_vram_used=2**20,
        )
        (gpu,) = read_gpus(root, pci_ids, lambda: None)
        assert gpu.kind == "integrated"
        assert gpu.memory_total == 512 * 2**20
        assert gpu.utilization is None

    def test_unknown_vendor_is_unknown_kind(self, tmp_path, pci_ids):
        root = tmp_path / "drm"
        root.mkdir()
        _card(root, tmp_path / "pci", 0, "0000:05:00.0", "0x1234", "0xabcd")
        (gpu,) = read_gpus(root, pci_ids, lambda: None)
        assert (gpu.vendor, gpu.kind, gpu.name) == ("1234", "unknown", "1234 GPU abcd")

    def test_a_card_without_ids_is_skipped(self, tmp_path, pci_ids):
        root = tmp_path / "drm"
        (root / "card0").mkdir(parents=True)
        (tmp_path / "pci").mkdir()
        (root / "card0" / "device").symlink_to(tmp_path / "pci")
        assert read_gpus(root, pci_ids, lambda: None) == []

    def test_missing_drm_root(self, tmp_path):
        assert read_gpus(tmp_path / "none", (), lambda: None) == []

    def test_missing_drm_root_keeps_the_nvidia_smi_gpus(self, tmp_path):
        gpus = read_gpus(tmp_path / "none", (), lambda: SMI_ROW)
        assert [g.name for g in gpus] == ["NVIDIA GeForce RTX 3060"]

    def test_real_machine_returns_a_list(self):
        assert isinstance(read_gpus(), list)
