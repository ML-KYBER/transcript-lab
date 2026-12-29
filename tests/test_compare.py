import json

import pytest

from conftest import paragraph, write_docx
from transcript_lab import compare
from transcript_lab.passes import align


def words(text):
    return [{"n": w} for w in text.split()]


def test_bound_inside_and_at_the_edges_of_a_replacement():
    ops = align(words("a b c d"), words("a x y z d"))
    assert compare.bound(ops, 1, "s") == 1
    assert compare.bound(ops, 3, "e") == 4
    assert compare.bound(ops, 2, "s") == 1
    assert compare.bound(ops, 2, "e") == 4


def test_disputed_joins_neighbouring_differences():
    ref = words("a b c d e")
    ops = {"one": align(ref, words("a x c d e")), "two": align(ref, words("a b y d e"))}
    assert compare.disputed(ops, ["one", "two"], 5) == [(1, 3)]
    assert compare.disputed(ops, ["one"], 5) == [(1, 2)]


def test_disputed_marks_an_addition_after_the_last_word():
    ref = words("a b")
    assert compare.disputed({"one": align(ref, words("a b c"))}, ["one"], 2) == [(2, 2)]


def regions(work):
    return json.loads((work / "regions.json").read_text(encoding="utf8"))["regions"]


def test_word_added_after_the_last_reference_word_is_shown(make_work, capsys):
    work = make_work(pk2="we are done", pk3="we are done now", wv3="we are done now", wtu="we are done")
    compare.main([str(work)])
    assert "pk3/wv3: now" in capsys.readouterr().out
    assert regions(work)[0]["pk3"] == "now"


def test_only_the_platform_differs(make_work, tmp_path, capsys):
    work = make_work(pk2="the margin is unchanged today", pk3="the margin is unchanged today",
                     wv3="the margin is unchanged today", wtu="the margin is unchanged today")
    docx = str(write_docx(tmp_path / "p.docx", [paragraph("The margin is changed today.")]))
    compare.main([str(work), "--platform", docx])
    assert regions(work) == []
    capsys.readouterr()
    compare.main([str(work), "--platform", docx, "--all"])
    [region] = regions(work)
    assert region["differ"] == ["pl"]
    assert region["pl"] == "changed"
    assert "pl: changed" in capsys.readouterr().out


def test_a_reference_that_is_not_there(make_work):
    with pytest.raises(SystemExit, match="there is no pass wv9, only pk2, wv3"):
        compare.main([str(make_work(pk2="we are done", wv3="we are done")), "--ref", "wv9"])
