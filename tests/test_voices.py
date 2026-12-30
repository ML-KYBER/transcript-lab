import numpy as np

from transcript_lab import speakers, voices


def heard(*rows):
    return [{"piece": piece, "voice": voice, "seconds": 30.0, "print": np.array(point, float)} for piece, voice, point in rows]


def test_the_same_voice_is_linked_from_piece_to_piece():
    groups = voices.same_people(heard((0, 0, (1, 0, 0)), (0, 1, (0, 1, 0)), (1, 0, (0.1, 1, 0)), (1, 1, (1, 0.1, 0)), (2, 0, (0, 0, 1))))
    assert sorted(sorted(g) for g in groups) == [[(0, 0), (1, 1)], [(0, 1), (1, 0)], [(2, 0)]]


def test_two_voices_of_one_piece_are_never_one_person():
    assert len(voices.same_people(heard((0, 0, (1, 0)), (0, 1, (1, 0.01))))) == 2


def test_scores_per_frame(monkeypatch):
    first = np.tile([0.99, 0.01], (100, 1))
    second = np.tile([0.02, 0.98], (50, 1))
    monkeypatch.setattr(voices, "hear_pieces", lambda audio: [(0, first), (100, second)])
    monkeypatch.setattr(voices, "voice_prints", lambda audio, pieces: heard((0, 0, (1, 0)), (1, 1, (1, 0)), (1, 0, (0, 1))))
    L, voiced = voices.frame_scores(None)
    assert L.shape == (2, 150) and voiced.all()
    assert (L[0] > 3).all() and (L[1] < -3).all()


def test_speakers_are_named_in_the_order_they_speak(monkeypatch):
    L = np.full((3, 300), -9.0)
    L[2, :100], L[0, 100:] = 9, 9
    monkeypatch.setattr(speakers, "require_mlx", lambda: None)
    monkeypatch.setattr(speakers, "frame_scores", lambda audio: (L, np.ones(300, bool)))
    ws = [{"raw": w, "s": k * 0.5, "e": k * 0.5 + 0.4} for k, w in enumerate("Good morning. Thank you very much.".split())]
    names, scores, *rest = speakers.find(ws, None)
    assert names == ["Speaker 1", "Speaker 2", "Speaker 3"]
    assert [names[k] for k in speakers.label(ws, scores, *rest)[-1]] == ["Speaker 1"] * 2 + ["Speaker 2"] * 4


def test_a_turn_ends_with_its_sentence():
    ws = [{"raw": w} for w in "We grew. Thank you, Ada. Now the next".split()]
    assert speakers.end_at_sentences([dict(w, s=k, e=k + 0.5) for k, w in enumerate(ws)], [0, 0, 0, 0, 1, 1, 1, 1]) == [0] * 5 + [1] * 3
