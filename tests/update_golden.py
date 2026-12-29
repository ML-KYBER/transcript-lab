import tempfile
from pathlib import Path

from golden_cases import GOLDEN, cases, prepare, run


def update():
    GOLDEN.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        folder = prepare(Path(tmp))
        for name, argv in cases().items():
            (GOLDEN / f"{name}.txt").write_text(run(folder, argv), encoding="utf8", newline="\n")
            print(f"tests/golden/{name}.txt")


if __name__ == "__main__":
    update()
