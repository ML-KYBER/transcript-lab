import pytest

from transcript_lab.places import find_places, kind_of, skipped


def kinds(work):
    return [(p["kind"], p["draft"], p["listed"]) for p in find_places(work)[2]]


@pytest.mark.parametrize(("mine", "heard", "kind"), [
    ("14 percent", ["40 percent"], "number"),
    ("fourteen", ["14"], "small word"),
    ("one", ["a"], "small word"),
    ("one", ["2"], "number"),
    ("is", ["is not"], "not"),
    ("isn't", ["is not"], "small word"),
    ("don't", ["do"], "not"),
    ("we'll", ["we will"], "small word"),
    ("the", ["a", ""], "small word"),
    ("lines", ["lions"], "word"),
    ("olborg", ["aalborg"], "name"),
])
def test_kinds(mine, heard, kind):
    assert kind_of(mine, heard, [mine, *heard], False, {"aalborg"}) == kind


def test_a_word_with_a_capital_is_a_name_unless_it_starts_a_sentence(make_work):
    work = make_work(co2="We met Kestrana today. Demand is high.", pk3="We met Castrana today. The man is high.",
                     wv3="We met Kestrana today. Demand is high.", qw3="We met Kestrana today. Demand is high.")
    assert kinds(work) == [("name", "Kestrana", True), ("word", "Demand", True)]


LONG = "Welcome to the third quarter call of Kestrana, and thank you for standing by this morning, everyone. Please go ahead."


def test_a_pass_that_skipped_a_stretch_has_no_say_there(make_work):
    work = make_work(co2=LONG, pk3=LONG.replace("Kestrana", "Castrana"), wv3="Q&A. Please go ahead.", qw3=LONG)
    [place] = find_places(work)[2]
    assert (place["draft"], place["differ"], place["said"], place["wv3"]) == (
        "Kestrana,", ["pk3"], {"pk3": "Castrana,", "qw3": "Kestrana,"}, None)
    [(name, start, end)] = skipped(work)
    assert name == "wv3" and start == 0 and end > 5


def test_a_stretch_that_two_passes_skipped_is_marked(make_work):
    work = make_work(co2=LONG, pk3="Please go ahead.", wv3="Please go ahead.", qw3=LONG)
    [place] = find_places(work)[2]
    assert place["differ"] == ["pk3", "wv3"] and place["draft"].endswith("everyone.") and not skipped(work)


def test_the_words_come_back_as_they_were_written(make_work):
    work = make_work(co2="It grew 14%, to $412 million.", pk3="It grew 40%, to $412 million.",
                     wv3="It grew 40% to $412 million.", qw3="It grew forty percent, to $412 million.")
    [place] = find_places(work)[2]
    assert (place["draft"], place["i0"], place["i1"]) == ("14%,", 2, 3)
    assert place["said"] == {"pk3": "40%,", "wv3": "40%", "qw3": "forty percent,"}
    assert place["differ"] == ["pk3", "wv3", "qw3"]
