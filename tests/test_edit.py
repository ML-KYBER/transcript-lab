import http.client
import json
import threading

import numpy as np
import pytest

from conftest import write_wav
from transcript_lab import edit, passes

DRAFT = "Good morning and welcome to Lumavic today. We grew 14% this year."
FINAL = "# Ada One\nGood morning and welcome to Lumavik today.\n\n# Bo Two\nWe grew 14% this year.\n"


@pytest.fixture
def work(make_work):
    folder = make_work(co2=DRAFT, pk3=DRAFT.replace("Lumavic", "Lumovic"), wv3=DRAFT.replace("Lumavic", "Lumavik"),
                       qw3=DRAFT.replace("14%", "40%"))
    write_wav(folder, np.random.default_rng(1).normal(0, 3000, 13 * passes.SR))
    return folder


def texts(data):
    return [" ".join(w for w, _, _ in data["words"][a:b]) for t in data["turns"] for a, b in t["paras"]]


def as_sent(text, state=None):
    turns = [{"sp": "Ada One", "paras": [text]}]
    return {"title": "A call", "turns": turns, "state": state or {"turns": turns}}


def test_it_starts_from_the_draft_with_every_place(work):
    data = edit.Job(work).data()
    assert texts(data) == [DRAFT]
    assert [(m["kind"], m["i0"], m["i1"]) for m in data["marks"]] == [("name", 5, 6), ("number", 9, 10)]
    assert data["marks"][0]["options"] == [{"text": "Lumavic", "by": ["co2", "qw3"]}, {"text": "Lumovic", "by": ["pk3"]},
                                           {"text": "Lumavik", "by": ["wv3"]}]
    assert data["state"] is None and data["duration"] == 13
    assert not (work / "final.txt").exists()


def test_a_text_that_is_there_is_taken_over(work):
    (work / "final.txt").write_text(FINAL, encoding="utf8")
    data = edit.Job(work).data()
    assert [t["sp"] for t in data["turns"]] == ["Ada One", "Bo Two"]
    assert texts(data) == ["Good morning and welcome to Lumavik today.", "We grew 14% this year."]
    assert [(m["kind"], m["i0"], m["i1"], m["settled"]) for m in data["marks"]] == [("name", 5, 6, True), ("number", 9, 10, False)]


def test_saving_writes_the_text_and_comes_back(work):
    job, state = edit.Job(work), {"turns": [], "sorted": "time"}
    job.save(as_sent("Good  morning.\n# not a speaker", state))
    assert (work / "final.txt").read_text(encoding="utf8") == "# Ada One\nGood morning. # not a speaker\n"
    assert not (work / "final-before.txt").exists()
    data = edit.Job(work).data()
    assert (data["title"], data["state"]) == ("A call", state)
    (work / "final.txt").write_text(FINAL, encoding="utf8")
    assert edit.Job(work).data()["state"] is None


def test_a_text_from_elsewhere_is_put_aside_once(work):
    (work / "final.txt").write_text(FINAL, encoding="utf8")
    job = edit.Job(work)
    job.save(as_sent("One."))
    job.save(as_sent("Two."))
    assert (work / "final-before.txt").read_text(encoding="utf8") == FINAL
    assert not (work / "final-before2.txt").exists()
    (work / "final.txt").write_text(FINAL + "\nMore.", encoding="utf8")
    job.save(as_sent("Three."))
    assert (work / "final-before.txt").read_text(encoding="utf8") == FINAL
    assert (work / "final-before2.txt").read_text(encoding="utf8") == FINAL + "\nMore."
    assert (work / "final.txt").read_text(encoding="utf8") == "# Ada One\nThree.\n"


def test_the_files_stay_in_the_work_folder(work):
    job = edit.Job(work)
    job.save(as_sent("Good morning and welcome to Lumavik today."))
    assert job.make({"what": "word", "title": "../A: call?"}) == {"files": ["A  call.docx"]}
    assert job.make({"what": "subtitles", "title": " "}) == {"files": ["transcript.srt", "transcript.vtt"]}
    assert (work / "A  call.docx").exists() and (work / "transcript.vtt").exists()


def test_a_word_file_changed_by_hand_is_kept(work):
    job, word = edit.Job(work), {"what": "word", "title": "A call"}
    job.save(as_sent("Good morning and welcome to Lumavik today."))
    assert job.make(word) == job.make(word) == {"files": ["A call.docx"]}
    job.save(as_sent("Good morning and welcome to Lumavik."))
    assert edit.Job(work).make(word) == {"files": ["A call.docx"]}
    (work / "A call.docx").write_bytes(b"changed in Word")
    assert edit.Job(work).make(word) == {"files": ["A call.docx", "A call-before.docx"]}
    assert (work / "A call-before.docx").read_bytes() == b"changed in Word"


@pytest.fixture
def page(work):
    server, url = edit.serve(edit.Job(work))
    port = server.server_port

    def ask(method, name, body=None, **headers):
        line = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
        path = name if name.startswith("/") else f"/{server.token}/{name}"
        line.request(method, path, None if body is None else json.dumps(body), {k.replace("_", "-"): v for k, v in headers.items()})
        answer = line.getresponse()
        return answer.status, answer.headers, answer.read()

    ask.ours = {"Origin": f"http://127.0.0.1:{port}", "Content_Type": "application/json"}
    ask.server = server
    yield ask
    server.shutdown()
    server.server_close()


def test_the_page_is_only_for_who_has_the_address(page):
    status, headers, body = page("GET", "")
    assert status == 200 and b"<title>Transcript Lab</title>" in body
    assert "default-src 'none'" in headers["Content-Security-Policy"] and "Access-Control-Allow-Origin" not in headers
    assert page.server.server_address[0] == "127.0.0.1"
    for method, name, headers in (("GET", "/", {}), ("GET", "/guess/data.json", {}), ("GET", "../final.txt", {}),
                                  ("GET", "data.json", {"Host": "evil.example"}), ("GET", "data.json", {"Host": "localhost"})):
        assert page(method, name, None, **headers)[0] == 404


@pytest.mark.parametrize("wrong", [{"Origin": "https://evil.example"}, {"Content_Type": "text/plain"}, {"Host": "evil.example"}])
def test_another_page_cannot_save(page, work, wrong):
    assert page("POST", "save", as_sent("Gone."), **{**page.ours, **wrong})[0] == 403
    assert page("POST", "save", as_sent("Gone."))[0] == 403
    assert page("POST", "data", as_sent("Gone."), **page.ours)[0] == 403
    assert not (work / "final.txt").exists()


def test_save_and_check_through_the_page(page, work):
    assert page("POST", "save", as_sent("Good evening."), **page.ours)[0] == 200
    status, _, body = page("POST", "check", {}, **page.ours)
    assert status == 200 and [p["words"] for p in json.loads(body)["unheard"]] == ["evening"]
    (work / "final.txt").write_text("no speaker", encoding="utf8")
    status, _, body = page("POST", "check", {}, **page.ours)
    assert status == 500 and "text before the first speaker line" in json.loads(body)["problem"]


def test_the_sound_comes_in_parts(page, work):
    whole = (work / "audio16k.wav").read_bytes()
    status, headers, body = page("GET", "sound.wav", None, Range="bytes=10-19")
    assert (status, headers["Content-Range"], body) == (206, f"bytes 10-19/{len(whole)}", whole[10:20])
    assert page("GET", "sound.wav", None, Range=f"bytes={len(whole) - 5}-")[2] == whole[-5:]
    assert page("GET", "sound.wav")[2] == whole
    assert page("GET", "sound.wav", None, Range=f"bytes={len(whole)}-")[0] == 416


@pytest.mark.parametrize("problem, told", [(ConnectionResetError, False), (ValueError, True)])
def test_a_browser_that_hangs_up_is_no_error(page, capsys, problem, told):
    try:
        raise problem
    except problem:
        page.server.handle_error(None, ("127.0.0.1", 1))
    assert bool(capsys.readouterr().err) == told


def test_it_knows_when_the_page_is_closed(page):
    line = http.client.HTTPConnection("127.0.0.1", page.server.server_port, timeout=5)
    line.request("GET", f"/{page.server.token}/open")
    answer = line.getresponse()
    assert answer.read(1) == b"\n" and page.server.pages == 1
    closed = threading.Event()
    answer.close()
    line.close()
    for _ in range(100):
        if not page.server.pages:
            break
        closed.wait(0.1)
    assert page.server.pages == 0
