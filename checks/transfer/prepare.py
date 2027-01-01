"""Build local study inputs from pinned datasets. Requires duckdb, not a GPU."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path
from zipfile import ZipFile

from protocol import INPUT_HASH

HERE = Path(__file__).resolve().parent
RULER = ("niah_single_1", "niah_multikey_2", "niah_multivalue", "vt")
LONG = ("passage_retrieval_en", "passage_count")
SAMPLES = 3


def obtain(folder):
    for name, spec in json.loads((HERE / "inputs.json").read_text()).items():
        p = folder / name
        if not p.exists():
            subprocess.run(
                ["curl", "-fLsS", "--retry", "2", spec["source"], "-o", str(p)],
                check=True,
            )
        assert p.stat().st_size == spec["bytes"]
        with p.open("rb") as f:
            assert hashlib.file_digest(f, "sha256").hexdigest() == spec["sha256"]


def examples(folder):
    import duckdb

    for task in RULER:
        frame = duckdb.read_parquet(str(folder / (task + ".parquet")))
        rows = frame.order('"index"').limit(SAMPLES).fetchall()
        for i, (number, text, gold, _) in enumerate(rows):
            assert number == i
            sep = "\nQuestion: " if task == "vt" else "\nWhat "
            archive, cut, last = text.rpartition(sep)
            assert cut and archive and last
            marker = "Answer: " if task == "vt" else "? "
            question, middle, answer = last.partition(marker)
            assert middle and answer
            tail = cut + question + ("?" if task != "vt" else "")
            yield task, i, str(number), archive, tail, answer, gold
    prompts = json.loads((folder / "dataset2prompt.json").read_text())
    with ZipFile(folder / "data.zip") as z:
        for task in LONG:
            header, ending = prompts[task].split("{context}")
            rows = z.read("data/" + task + ".jsonl").splitlines()
            for i in range(SAMPLES):
                row = json.loads(rows[i])
                archive = header + row["context"]
                question, cue = ending.format(input=row["input"]).rsplit("\n\n", 1)
                yield task, i, row["_id"], archive, question, cue, row["answers"]


def build(folder):
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    folder.mkdir(parents=True, exist_ok=True)
    obtain(folder)
    items = []
    for task, i, source_id, archive, question, cue, targets in examples(folder):
        items.append(
            {
                "task": task,
                "index": i,
                "source_id": source_id,
                "prefix": "<|im_start|>user\n" + archive,
                "suffix": question
                + "<|im_end|>\n<|im_start|>assistant\n"
                + cue.rstrip(),
                "targets": targets,
            }
        )
    assert len(items) == SAMPLES * (len(RULER) + len(LONG))
    payload = json.dumps(items, ensure_ascii=False, separators=(",", ":")).encode()
    assert hashlib.sha256(payload).hexdigest() == INPUT_HASH
    (folder / "prompts.json").write_bytes(payload)
    print(len(items), "prompts", hashlib.sha256(payload).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    build(parser.parse_args().folder)
