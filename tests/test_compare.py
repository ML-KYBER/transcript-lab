import json

import pytest

from conftest import paragraph, write_docx
from transcript_lab import compare, places
from transcript_lab.passes import align


def words(text):
    return [{"n": w} for w in text.split()]


def test_bound_inside_and_at_the_edges_of_a_replacement():
    ops = align(words("a b c d"), words("a x y z d"))
    assert places.bound(ops, 1, "s") == 1
    assert places.bound(ops, 3, "e") == 4
    assert places.bound(ops, 2, "s") == 1
    assert places.bound(ops, 2, "e") == 4


def test_disputed_joins_neighbouring_differences():
    ref = words("a b c d e")
    ops = {"one": align(ref, words("a x c d e")), "two": align(ref, words("a b y d e"))}
    assert places.disputed(ops, ["one", "two"], 5) == [(1, 3)]
    assert places.disputed(ops, ["one"], 5) == [(1, 2)]


def test_disputed_marks_an_addition_after_the_last_word():
    ref = words("a b")
    assert places.disputed({"one": align(ref, words("a b c"))}, ["one"], 2) == [(2, 2)]


def regions(work):
    return json.loads((work / "regions.json").read_text(encoding="utf8"))["regions"]


def test_word_added_after_the_last_reference_word_is_shown(make_work, capsys):
    work = make_work(co2="we are done", pk3="we are done now", wv3="we are done now", qw3="we are done")
    compare.main([str(work)])
    assert "pk3/wv3: now" in capsys.readouterr().out
    assert regions(work)[0]["pk3"] == "now"


def test_a_pass_alone_is_shown_if_it_is_parakeet_or_qwen(make_work, capsys):
    work = make_work(co2="we saw one plant and later on two lines there", pk3="we saw a plant and later on two lines there",
                     wv3="we saw one plant and earlier on two lines there", qw3="we saw one plant and later on two lions there")
    compare.main([str(work)])
    out = capsys.readouterr().out
    assert "small word [pk3] ...we saw [one] plant and later on...  -> pk3: a" in out
    assert "word [qw3] ...and later on two [lines] there...  -> qw3: lions" in out
    assert "earlier" not in out
    compare.main([str(work), "--all"])
    assert "wv3: earlier" in capsys.readouterr().out


def test_in_danish_the_places_are_those_where_edda_differs(make_work, capsys):
    work = make_work(wv3="vi vokser hurtig og tjener penge i dag", ed2="vi vokser hurtigt og tjener penge i dag",
                     pk3="vi vokser hurtig og tjente penge i dag", qw3="vi vokser hurtig og tjener penger i dag")
    compare.main([str(work)])
    out = capsys.readouterr().out
    assert "word [ed2] ...vi vokser [hurtig] og tjener penge i...  -> ed2: hurtigt" in out
    assert "reference wv3" in out and "2 regions, 1 shown." in out


def test_in_another_language_without_cohere_two_passes_must_differ(make_work, capsys):
    work = make_work(wv3="vi växer snabbt och tjänar pengar i dag", pk3="vi växer snabb och tjänar pengar i dag",
                     qw3="vi växer snabb och tjäna pengar i dag")
    compare.main([str(work)])
    out = capsys.readouterr().out
    assert "[pk3+qw3] ...vi växer [snabbt] och" in out and "tjäna]" not in out
    assert "2 regions, 1 shown." in out


def test_a_given_name_is_shown_even_if_one_pass_wrote_it(make_work, capsys):
    work = make_work(co2="the plant in olborg grew fast", pk3="the plant in olborg grew fast",
                     wv3="the plant in aalborg grew vast", qw3="the plant in olborg grew fast")
    compare.main([str(work)])
    assert "aalborg" not in capsys.readouterr().out
    path = work / "pass_wv3.json"
    path.write_text(json.dumps(json.loads(path.read_text(encoding="utf8")) | {"prompt": "Aalborg, Gdansk"}), encoding="utf8")
    compare.main([str(work)])
    assert "name [wv3] ...the plant in [olborg] grew fast...  -> wv3: aalborg" in (out := capsys.readouterr().out)
    assert "vast" not in out


def test_a_number_in_words_is_no_difference(make_work, capsys):
    work = make_work(co2="it grew 14% to 412 million", pk3="it grew fourteen percent to 412 million",
                     wv3="it grew 40% to 412 million", qw3="it grew 14% to four hundred and twelve million")
    compare.main([str(work), "--all"])
    out = capsys.readouterr().out
    assert [r["differ"] for r in regions(work)] == [["wv3"]]
    assert "[wv3] ...it grew [14] percent to 412 million...  -> wv3: 40" in out
    assert "1 regions, 1 shown." in out


def test_only_the_platform_differs(make_work, tmp_path, capsys):
    work = make_work(co2="the margin is unchanged today", pk3="the margin is unchanged today",
                     wv3="the margin is unchanged today", qw3="the margin is unchanged today")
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
    with pytest.raises(SystemExit, match="there is no pass wv9, only co2, wv3"):
        compare.main([str(make_work(co2="we are done", wv3="we are done")), "--ref", "wv9"])
