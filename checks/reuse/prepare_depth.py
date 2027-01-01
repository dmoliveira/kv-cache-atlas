"""Extract documents 0–5 using the same Qwen chat boundary as the task pilot."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

from budget import requests
from panels import TASK

HERE = Path(__file__).resolve().parent
NAME = TASK + ".parquet"


def prepare(folder):
    import duckdb

    folder.mkdir(parents=True, exist_ok=True)
    source = json.loads((HERE.parent / "transfer/inputs.json").read_text())[NAME]
    path = folder / NAME
    if not path.exists():
        subprocess.run(
            ["curl", "-fLsS", "--retry", "2", source["source"], "-o", str(path)],
            check=True,
        )
    assert path.stat().st_size == source["bytes"]
    assert hashlib.sha256(path.read_bytes()).hexdigest() == source["sha256"]
    rows = duckdb.read_parquet(str(path)).order('"index"').limit(6).fetchall()
    assert len(rows) == 6
    data = []
    for i, (number, text, gold, _) in enumerate(rows):
        archive, cut, last = text.rpartition("\nWhat ")
        question, end, cue = last.partition("? ")
        assert number == i and cut and end and archive and question and cue
        case = {
            "task": TASK,
            "index": i,
            "source_id": str(number),
            "prefix": "<|im_start|>user\n" + archive,
            "suffix": cut
            + question
            + "?<|im_end|>\n<|im_start|>assistant\n"
            + cue.rstrip(),
            "targets": gold,
        }
        assert len(requests(case)) == 8
        data.append(case)
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError("Enable assertions")
    payload = prepare(args.folder)
    print("Six documents", hashlib.sha256(payload).hexdigest())
    (args.folder / "depth.json").write_bytes(payload)
