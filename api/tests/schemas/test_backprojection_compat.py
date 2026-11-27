"""A default Back-projection node keeps its JSON dump, hence its cache key (R-API-30).

The literal below is the dump taken before the ground grid fields existed; the new fields are
left out of the dump while they hold their defaults.
"""

from sar_sim.schemas.processing import BackprojectionNode

DEFAULT_JSON = (
    '{"id":"n3","block":"backprojection","input":"n2","window":"kaiser","kaiser_beta":2.5,'
    '"taylor_nbar":4,"taylor_sidelobe_level":30.0,"region":"targets","patch_size":128,'
    '"interpolation_taps":8,"interpolation_beta":2.5}'
)
BASE = {"id": "n3", "block": "backprojection", "input": "n2"}


def test_default_dump_unchanged():
    """R-API-30, S7.4: new fields at their defaults leave the dump (and the key) as it was."""
    assert BackprojectionNode(**BASE).model_dump_json() == DEFAULT_JSON
    explicit = BackprojectionNode(
        **BASE,
        grid="zero_doppler",
        subaperture_center=None,
        subaperture_span=None,
        focus_height=0.0,
        pixel_spacing=None,
    )
    assert explicit.model_dump_json() == DEFAULT_JSON


def test_non_default_fields_dumped():
    """R-API-30: a field off its default appears in the dump."""
    dump = BackprojectionNode(**BASE, grid="ground").model_dump_json()
    assert dump.endswith(',"grid":"ground"}')
