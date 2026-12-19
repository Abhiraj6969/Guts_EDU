import base64
from types import SimpleNamespace
from xml.etree import ElementTree as ET

import numpy as np
import pytest

from app.education.visual_notes import choose, diagram
from ui.hologram import Governor
from ui.signal_meter import energy


def test_pressure_needs_repeated_samples_and_slow_recovery():
    g = Governor()
    assert [g.sample(0, True) for _ in range(4)] == [1, 1, 1, 0]
    assert all(g.sample(0, False) == 0 for _ in range(19))
    assert g.sample(0, False) == 1
    for _ in range(9):
        g.sample(100, False)
    assert g.eco
    assert g.sample(0, False) == 0


@pytest.mark.parametrize("title", ["Uniform motion", "Definition of Netizen", "CIA triad", "Chain rule"])
def test_focus_in_svg_without_changing_original(title):
    v = choose(SimpleNamespace(title=title, section_start=True, graph=False))
    original = diagram(v)
    for i in range(1, 7 if v.kind == "motion" else len(v.labels) + 1):
        raw = base64.b64decode(diagram(v, i).split(",")[1])
        ET.fromstring(raw)
        assert b"#ffc664" in raw
    assert original == diagram(v)


def test_signal_energy():
    assert energy(np.array([])) == 0
    assert energy(np.zeros(40)) == 0
    assert energy(np.array([-0.1, 0.1])) == pytest.approx(0.5)
    assert energy(np.ones(40)) == 1


def test_json_decoded_fraction():
    from app.education.visual_notes import clean

    assert clean("v = \frac{100}{2} = 50 km/h") == "v = (100)/(2) = 50 km/h"
    assert clean(r"$ v $ is velocity") == "v is velocity"
    assert clean("Price $50") == "Price $50"
