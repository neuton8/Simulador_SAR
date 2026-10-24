import pytest

from sar_sim.core import blocks, pipelines, registry
from sar_sim.core.blocks import Domains, block
from sar_sim.core.pipelines import get_pipeline, list_pipelines, register_pipeline
from sar_sim.core.registry import primitive, stage

TIME = Domains("time", "time")
ANY = Domains(None, None)


@pytest.fixture(autouse=True)
def isolated(monkeypatch):
    monkeypatch.setattr(blocks, "_BLOCKS", {})
    monkeypatch.setattr(registry, "_STAGES", {})
    monkeypatch.setattr(registry, "_PRIMITIVES", {})
    monkeypatch.setattr(pipelines, "_PIPELINES", {})

    @primitive(name="p", group="signal", equation="y = x", symbols={"x": "input"})
    def p(x):
        """Return x."""
        return x

    def make(name):
        return stage(name=name, title=name, primitives=[p])

    @block(name="src", title="Src", category="source", produces=TIME)
    @make("src")
    def src():
        return None

    @block(
        name="fft_r",
        title="Fft r",
        category="transform",
        accepts=Domains("time", None),
        produces=Domains("frequency", None),
    )
    @make("fft_r")
    def fft_r(x):
        return x

    @block(
        name="ifft_r",
        title="Ifft r",
        category="transform",
        accepts=Domains("frequency", None),
        produces=Domains("time", None),
    )
    @make("ifft_r")
    def ifft_r(x):
        return x

    @block(name="ana", title="Ana", category="analysis", accepts=ANY, produces=ANY)
    @make("ana")
    def ana(x):
        return x


def _register(**overrides):
    args = {
        "name": "p",
        "title": "P",
        "summary": "S",
        "blocks": ("fft_r", "ifft_r"),
        "accepts": TIME,
        "produces": TIME,
    }
    args.update(overrides)
    return register_pipeline(**args)


class TestRegister:
    def test_returns_and_stores_the_meta(self):
        meta = _register()
        assert meta.blocks == ("fft_r", "ifft_r")
        assert get_pipeline("p") is meta

    def test_list_is_sorted_by_name(self):
        _register(name="b")
        _register(name="a")
        assert [m.name for m in list_pipelines()] == ["a", "b"]

    @pytest.mark.parametrize(
        ("overrides", "message"),
        [
            ({"name": ""}, "name must not be empty"),
            ({"title": ""}, "must have a title"),
            ({"summary": ""}, "must have a summary"),
            ({"blocks": ()}, "at least one block"),
            ({"accepts": Domains("time", None)}, "must accept a domain on both axes"),
            ({"produces": Domains(None, "time")}, "must produce a domain on both axes"),
            ({"blocks": ("nope",)}, "unknown block 'nope'"),
            ({"blocks": ("src",)}, "cannot contain the source block"),
            ({"blocks": ("ana",)}, "cannot contain the analysis block"),
            ({"blocks": ("ifft_r",)}, "needs range frequency"),
            ({"blocks": ("fft_r",)}, "produces"),
        ],
    )
    def test_errors(self, overrides, message):
        with pytest.raises(ValueError, match=message):
            _register(**overrides)

    def test_duplicate(self):
        _register()
        with pytest.raises(ValueError, match="already registered"):
            _register()


class TestLookup:
    def test_unknown(self):
        with pytest.raises(KeyError, match="Unknown pipeline"):
            get_pipeline("nope")
