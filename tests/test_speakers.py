import numpy as np
import pytest

from conftest import write_wav
from transcript_lab import speakers


def timed(*starts):
    return [{"s": s, "e": s + 0.4} for s in starts]


def test_parse_speakers():
    names, spans = speakers.parse_speakers([" Ada One =00:01-00:05,01:00-01:02", "Bo=7-9"])
    assert names == ["Ada One", "Bo"]
    assert spans == [[(1.0, 5.0), (60.0, 62.0)], [(7.0, 9.0)]]


def test_a_speaker_without_a_stretch():
    with pytest.raises(SystemExit, match="'Ada One' has no stretch"):
        speakers.parse_speakers(["Ada One"])


@pytest.mark.parametrize(("stretch", "message"), [
    ("00:20-00:30", "Bo: 00:20.0-00:30.0 is outside the recording"),
    ("00:06-00:09", "Bo: less than a second of speech"),
])
def test_a_stretch_must_hold_speech(stretch, message, tmp_path):
    noise = np.random.default_rng(1).normal(0, 3000, 5 * speakers.SR)
    write_wav(tmp_path, np.r_[noise, np.zeros(5 * speakers.SR)])
    with pytest.raises(SystemExit, match=message):
        speakers.main([str(tmp_path), "--speaker", "Ada=0-4", "--speaker", f"Bo={stretch}"])


def test_pitch_separates():
    assert speakers.pitch_separates([100.0, 200.0, 130.0])
    assert not speakers.pitch_separates([100.0, 110.0])
    assert not speakers.pitch_separates([100.0, None])
    assert not speakers.pitch_separates([100.0])


def test_runs_of():
    assert speakers.runs_of(timed(0, 1, 2), [0, 0, 1]) == [
        {"sp": 0, "i0": 0, "s": 0, "i1": 1, "e": 1.4},
        {"sp": 1, "i0": 2, "s": 2, "i1": 2, "e": 2.4},
    ]


def test_smooth_fills_a_weak_word_between_the_same_voice():
    assert speakers.smooth(timed(0, 1, 2), [0, 1, 0], [9, 0, 9]) == [0, 0, 0]


def test_smooth_cuts_at_the_longest_pause():
    assert speakers.smooth(timed(0, 0.5, 3, 3.5), [0, 1, 0, 1], [9, 0, 0, 9]) == [0, 0, 1, 1]


def test_smooth_fills_weak_ends():
    assert speakers.smooth(timed(0, 1, 2), [-1, 1, -1], [0, 9, 0]) == [1, 1, 1]


def test_absorb_blips():
    ws = timed(0, 1, 2, 3, 4)
    assert speakers.absorb_blips(ws, [0, 0, 1, 0, 0], [9, 9, 5, 9, 9]) == [0, 0, 0, 0, 0]
    assert speakers.absorb_blips(ws, [0, 0, 1, 0, 0], [9, 9, speakers.CERTAIN, 9, 9]) == [0, 0, 1, 0, 0]
    assert speakers.absorb_blips(ws, [0, 1, 1, 1, 0], [9, 5, 5, 5, 9]) == [0, 1, 1, 1, 0]
