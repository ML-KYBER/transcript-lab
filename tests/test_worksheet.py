import json

import numpy as np

from conftest import write_wav
from transcript_lab import passes, worksheet


def label(work, *turns, L=None):
    first = json.loads((work / "pass_co2.json").read_text(encoding="utf8"))["words"]
    names = list(dict.fromkeys(name for name, _, _ in turns))
    spoken = [{"sp": name, "s": first[a]["s"], "e": first[b - 1]["e"], "i0": a, "i1": b - 1} for name, a, b in turns]
    (work / "speakers.json").write_text(json.dumps({"ref": "co2", "marked": False, "speakers": names, "turns": spoken, "words": first}),
                                        encoding="utf8")
    if L is not None:
        np.savez(work / "speaker_frames.npz", L=L, voiced=np.ones(L.shape[1], bool), f0=np.zeros(L.shape[1]), names=np.array(names))


def test_the_draft_has_the_turns_and_one_sentence_a_line(make_work):
    work = make_work(co2="Good morning. We grew. Thank you.")
    label(work, ("Speaker 1", 0, 4), ("Speaker 2", 4, 6))
    assert worksheet.write(work) == 0
    assert (work / "draft.txt").read_text(encoding="utf8") == "# Speaker 1\nGood morning.\nWe grew.\n\n# Speaker 2\nThank you.\n"


def test_a_place_shows_what_every_pass_heard(make_work):
    work = make_work(co2="It grew 14% to 412 million.", pk3="It grew 40% to 412 million.", wv3="It grew 40% to 412 million.",
                     qw3="It grew to 412 million.")
    worksheet.write(work)
    text = (work / "worksheet.md").read_text(encoding="utf8")
    assert "It grew [1 number, 00:02.0: 14% | 40% (pk3, wv3) | nothing (qw3)] to 412 million." in text
    assert "- number: 1" in text


def test_silence_inside_a_sentence_is_marked_and_a_pause_after_one_is_not(make_work):
    work = make_work(co2="guidance is changed. And now more")
    noise = np.random.default_rng(1).normal(0, 3000, 6 * passes.SR)
    noise[int(1.55 * passes.SR):int(1.95 * passes.SR)] = 0
    noise[int(2.55 * passes.SR):int(2.95 * passes.SR)] = 0
    write_wav(work, noise)
    found = worksheet.marks(work)[-1]
    assert [(p["kind"], p["t"], p["e"], p["i0"]) for p in found] == [("silence", 1.55, 1.95, 2)]
    worksheet.write(work)
    assert "guidance is [1 silence, 00:01.6: no sound at all for 0.4 s] changed." in (work / "worksheet.md").read_text(encoding="utf8")


def test_a_voice_inside_another_turn_is_marked(make_work):
    work = make_work(co2="we expect to grow again next year Thank you")
    L = np.full((2, 900), -9.0)
    L[0, :700], L[1, 700:], L[1, 320:360] = 9, 9, 9
    label(work, ("Ada", 0, 7), ("Bo", 7, 9), L=L)
    found = worksheet.marks(work)[-1]
    assert [(p["kind"], p["who"], p["t"], p["e"]) for p in found] == [("another voice", "Bo", 3.2, 3.6)]
    worksheet.write(work)
    assert "we expect to [1 another voice, 00:03.2 to 00:03.6: Bo] grow again" in (work / "worksheet.md").read_text(encoding="utf8")


def test_silence_between_two_people_is_not_marked(make_work):
    work = make_work(co2="over the life of the contract Understood and one more")
    noise = np.random.default_rng(1).normal(0, 3000, 11 * passes.SR)
    noise[int(5.55 * passes.SR):int(5.98 * passes.SR)] = 0
    write_wav(work, noise)
    L = np.full((2, 1100), -9.0)
    L[0, :600], L[1, 600:] = 9, 9
    label(work, ("Ada", 0, 8), ("Bo", 8, 10), L=L)
    assert [p["kind"] for p in worksheet.marks(work)[-1]] == ["another voice"]


def test_paragraphs_break_at_a_pause_after_enough_words():
    words = [{"w": "word." if k % 10 == 9 else "word", "s": k * 0.4 + (k >= 70), "e": k * 0.4 + 0.3 + (k >= 70)} for k in range(200)]
    cuts = worksheet.paragraphs(words, 0, 200)
    assert cuts[0] == (0, 70)
    assert all(b - a <= 2 * worksheet.LONG + worksheet.SHORT for a, b in cuts)
    assert [a for a, _ in cuts[1:]] == [b for _, b in cuts[:-1]] and cuts[-1][1] == 200
