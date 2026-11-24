from sar_sim.model import docs
from sar_sim.model.docs import (
    DOCS_PATH,
    GENERATE_COMMAND,
    anchor,
    main,
    mermaid_id,
    render_markdown,
)
from sar_sim.model.graph import build_model


def test_docs_page_is_current():
    assert DOCS_PATH.read_text() == render_markdown(build_model()), (
        f"docs/MODEL.md is stale; regenerate it with: {GENERATE_COMMAND}"
    )


def test_anchor():
    assert anchor("Point-target echo") == "point-target-echo"
    assert anchor("PRF") == "prf"


def test_mermaid_id():
    assert mermaid_id("input.prf") == "input_prf"
    assert mermaid_id("chirp") == "chirp"


def test_structure():
    text = render_markdown(build_model())
    for fragment in (
        "## Design story",
        "### 1. Waveform",
        "### 2. Pulse compression",
        "### 10. Presum",
        "#### Chirp",
        "#### Stop-and-go",
        "### 11. Range FFT",
        "### 22. Point-target analysis",
        "#### Range FFT",
        "use in stage `range_fft`",
        "Used by a stage but not yet in the graph (8): `hyperbolic_azimuth_replica`,",
        "4 ok, 0 issue, 172 unreviewed, of 176 nodes.",
        "[Azimuth presum: k = 1; Receiver noise: Off]",
        "`separable_islr_2d`",
    ):
        assert fragment in text
    # The overview plus Signal, Antenna, Geometry, Radiometry, Sampling, Echo, Range processing,
    # Azimuth processing and Quality.
    assert text.count("```mermaid") == 10
    assert text.endswith("\n")
    assert not text.endswith("\n\n")


def test_main_writes_file(tmp_path, monkeypatch):
    target = tmp_path / "MODEL.md"
    monkeypatch.setattr(docs, "DOCS_PATH", target)
    main()
    assert target.read_text() == render_markdown(build_model())
