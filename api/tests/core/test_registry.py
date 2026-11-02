import pytest

from sar_sim.core import registry
from sar_sim.core.registry import (
    Param,
    Step,
    get_primitive,
    get_stage,
    list_primitives,
    list_stages,
    primitive,
    stage,
)


@pytest.fixture(autouse=True)
def isolated_registry(monkeypatch):
    monkeypatch.setattr(registry, "_PRIMITIVES", {})
    monkeypatch.setattr(registry, "_STAGES", {})


def _register(name="dummy", group="signal", **kwargs):
    args = {"equation": "y = x", "symbols": {"x": "input"}, "params": [Param("x", "s", symbol="x")]}
    args.update(kwargs)

    @primitive(name=name, group=group, **args)
    def fn(x):
        """Return x unchanged.

        More text.
        """
        return x

    return fn


class TestPrimitiveDecorator:
    def test_returns_same_function_and_attaches_meta(self):
        fn = _register()
        assert fn(3) == 3
        assert fn.__primitive__.name == "dummy"
        assert fn.__primitive__.summary == "Return x unchanged."
        assert fn.__primitive__.module == __name__
        assert get_primitive("dummy") is fn.__primitive__

    def test_reference_defaults_empty(self):
        assert _register().__primitive__.reference == ""

    def test_reference_is_stored(self):
        fn = _register(reference="Handout eq. (1.1)")
        assert fn.__primitive__.reference == "Handout eq. (1.1)"

    def test_summary_empty_without_docstring(self):
        @primitive(name="nodoc", group="signal", equation="y", symbols={"y": "y"})
        def fn():
            return 1

        assert fn.__primitive__.summary == ""

    def test_duplicate_name_rejected(self):
        _register()
        with pytest.raises(ValueError, match="already registered"):
            _register()

    def test_empty_name_rejected(self):
        with pytest.raises(ValueError, match="name"):
            _register(name="")

    def test_unknown_group_rejected(self):
        with pytest.raises(ValueError, match="bogus"):
            _register(group="bogus")

    def test_blank_equation_rejected(self):
        with pytest.raises(ValueError, match="equation"):
            _register(equation="   ")

    def test_empty_symbols_rejected(self):
        with pytest.raises(ValueError, match="symbols"):
            _register(symbols={})

    def test_duplicate_params_rejected(self):
        with pytest.raises(ValueError, match="Duplicate param"):
            _register(params=[Param("x", "s"), Param("x", "Hz")])


class TestListing:
    def test_filter_and_sort(self):
        _register("b_prim", "signal")
        _register("a_prim", "signal")
        _register("c_prim", "quality")
        assert [m.name for m in list_primitives()] == ["c_prim", "a_prim", "b_prim"]
        assert [m.name for m in list_primitives("quality")] == ["c_prim"]

    def test_unknown_group_rejected(self):
        with pytest.raises(ValueError, match="bogus"):
            list_primitives("bogus")

    def test_unknown_primitive_raises_key_error(self):
        with pytest.raises(KeyError):
            get_primitive("nope")

    def test_unknown_stage_raises_key_error(self):
        with pytest.raises(KeyError):
            get_stage("nope")


class TestStageDecorator:
    def test_registers_primitive_names(self):
        p = _register()

        @stage(name="st", title="Stage", primitives=[p])
        def run():
            """Run it."""

        assert run.__stage__.primitives == ("dummy",)
        assert get_stage("st").summary == "Run it."
        assert [m.name for m in list_stages()] == ["st"]

    def test_rejects_non_primitive(self):
        with pytest.raises(ValueError, match="not a registered primitive"):
            stage(name="st", title="Stage", primitives=[lambda: 1])

    def test_rejects_duplicate_empty_and_untitled(self):
        p = _register()
        stage(name="st", title="Stage", primitives=[p])(lambda: 1)
        with pytest.raises(ValueError, match="already registered"):
            stage(name="st", title="Stage", primitives=[p])
        with pytest.raises(ValueError, match="at least one"):
            stage(name="st2", title="Stage", primitives=[])
        with pytest.raises(ValueError, match="title"):
            stage(name="st3", title="", primitives=[p])
        with pytest.raises(ValueError, match="name"):
            stage(name="", title="Stage", primitives=[p])

    def test_steps_are_stored_with_primitive_names(self):
        p = _register()

        @stage(
            name="st",
            title="Stage",
            primitives=[p],
            steps=[
                Step("First", "Do $x$.", equation="y = x", primitives=(p,)),
                Step("Second", "Done."),
            ],
        )
        def run():
            """Run it."""

        steps = get_stage("st").steps
        assert [s.title for s in steps] == ["First", "Second"]
        assert steps[0].primitives == ("dummy",)
        assert steps[0].equation == "y = x"
        assert steps[1].primitives == ()

    def test_step_reference(self):
        p = _register()

        @stage(
            name="st",
            title="Stage",
            primitives=[p],
            steps=[
                Step("First", "Do.", reference="C&W eq. (4.1)"),
                Step("Second", "Done."),
            ],
        )
        def run():
            """Run it."""

        steps = get_stage("st").steps
        assert steps[0].reference == "C&W eq. (4.1)"
        assert steps[1].reference == ""

    def test_stage_without_steps(self):
        p = _register()
        stage(name="st", title="Stage", primitives=[p])(lambda: 1)
        assert get_stage("st").steps == ()

    def test_step_primitive_must_belong_to_the_stage(self):
        p = _register()
        other = _register(name="other")
        with pytest.raises(ValueError, match="not one of the stage primitives"):
            stage(
                name="st",
                title="Stage",
                primitives=[p],
                steps=[Step("First", "Text", primitives=(other,))],
            )

    def test_step_needs_title_and_text(self):
        p = _register()
        with pytest.raises(ValueError, match="without a title or text"):
            stage(name="st", title="Stage", primitives=[p], steps=[Step("", "Text")])
        with pytest.raises(ValueError, match="without a title or text"):
            stage(name="st", title="Stage", primitives=[p], steps=[Step("Title", "")])
