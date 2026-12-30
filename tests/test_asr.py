import re

import numpy as np

from transcript_lab.asr import apart
from transcript_lab.models import MODELS, VERSIONS, words_of
from transcript_lab.timing import borrow_times, fill_times, sentences
from transcript_lab.voices import DIARISER, EARS


def words(text):
    return [{"w": w, "p": 0.9} for w in text.split()]


def heard(text, step=1.0):
    return [{"n": n, "raw": n, "s": k * step, "e": k * step + 0.5, "p": 0.9} for k, n in enumerate(text.split())]


def times(ws):
    return [(w["w"], w["s"], w["e"]) for w in ws]


def test_a_word_has_the_confidence_of_its_weakest_token():
    offsets = [(0, 3), (3, 7), (7, 8), (8, 13)]
    assert words_of("Lumavik, grew", offsets, np.log([0.9, 0.5, 0.8, 0.7])) == [{"w": "Lumavik,", "p": 0.5}, {"w": "grew", "p": 0.7}]


def test_sentences_that_edda_glues_together_come_apart():
    assert apart("ligger på toppenPå den side.Marginen var 7,5.Og") == "ligger på toppen På den side. Marginen var 7,5. Og"
    kept = "SimCorp voksede f.eks. 3,5% p.a. i U.S. med iPhone, bl.a. pHværdien"
    assert apart(kept) == kept


def test_times_come_from_the_first_pass_that_heard_the_word():
    ws = words("We grew, 14%.")
    borrow_times(ws, 0, 10, [heard("we grew"), heard("we grew 14 percent", step=2.0)])
    assert times(ws) == [("We", 0.0, 0.5), ("grew,", 1.0, 1.5), ("14%.", 4.0, 6.5)]


def test_times_are_only_borrowed_from_nearby():
    ws = words("thank you")
    borrow_times(ws, 100, 110, [heard("thank you")])
    assert all("s" not in w for w in ws)


def test_a_word_nobody_else_heard_is_placed_between_its_neighbours():
    ws = words("we never grew")
    ws[0].update(s=1.0, e=1.2)
    ws[2].update(s=2.4, e=2.9)
    assert times(fill_times(ws, 0.0, 3.0)) == [("we", 1.0, 1.2), ("never", 1.371, 2.229), ("grew", 2.4, 2.9)]


def test_words_without_any_time_share_the_stretch():
    assert times(fill_times(words("ab cd"), 10.0, 15.0)) == [("ab", 10.0, 12.0), ("cd", 13.0, 15.0)]
    assert fill_times([], 0.0, 1.0) == []


def test_times_never_run_backwards():
    ws = words("one two three")
    for w, s, e in zip(ws, (1.0, 0.8, 2.0), (1.4, 1.2, 2.2), strict=True):
        w.update(s=s, e=e)
    filled = fill_times(ws, 0.0, 3.0)
    assert all(a["e"] <= b["s"] and a["s"] <= a["e"] for a, b in zip(filled, filled[1:], strict=False))


def test_sentences():
    ws = fill_times(words('We grew. "Really?" In Q1'), 0.0, 24.0)
    assert [s["text"] for s in sentences(ws)] == ["We grew.", '"Really?"', "In Q1"]
    assert sentences(ws)[0]["s"] == 0.0 and sentences(ws)[-1]["e"] == 24.0
    assert sentences([]) == []


def test_what_mlx_audio_loads_is_held_at_one_version():
    assert set(VERSIONS) == {MODELS["co2"], MODELS["ed2"], MODELS["qw3"], DIARISER, EARS}
    assert all(re.fullmatch(r"[0-9a-f]{40}", v) for v in VERSIONS.values())
