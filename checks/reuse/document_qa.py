"""LongBench v1 document questions, in source order and without truncation."""

import argparse
import hashlib
import json
import re
import string
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

TASKS = ("qasper", "multifieldqa_en", "2wikimqa")
COUNT = 6
# Union of questions hitting the 32-token ceiling in either checkpoint.
RETEST = (4, 9, 10, 11, 12, 13)
EXTENDED = 128
HERE = Path(__file__).resolve().parent
INPUT = "cc8c6f01188bcf654f1ab24e523927631f9735531916c92e4cbff357e660c69b"


def words(s):
    lower = s.lower().translate(str.maketrans("", "", string.punctuation))
    return re.sub(r"\b(a|an|the)\b", " ", lower).split()


def grade(response, answers):
    pred = words(response)
    scores = []
    for text in answers:
        gold = words(text)
        hits = sum((Counter(pred) & Counter(gold)).values())
        scores.append(2 * hits / (len(pred) + len(gold)) if hits else 0.0)
    return max(scores), int(any(pred == words(x) and pred for x in answers))


def prepare(folder):
    manifest = json.loads((HERE.parent / "transfer/inputs.json").read_text())
    for name in ("data.zip", "dataset2prompt.json"):
        with (folder / name).open("rb") as f:
            assert (
                hashlib.file_digest(f, "sha256").hexdigest() == manifest[name]["sha256"]
            )
    prompts = json.loads((folder / "dataset2prompt.json").read_text())
    cases = []
    with ZipFile(folder / "data.zip") as z:
        for task in TASKS:
            before, after = prompts[task].split("{context}")
            for line in z.read("data/" + task + ".jsonl").splitlines()[:COUNT]:
                r = json.loads(line)
                cases.append(
                    {
                        "task": "document_qa",
                        "dataset": task,
                        "index": len(cases),
                        "source_id": r["_id"],
                        "prefix": "<|im_start|>user\n" + before + r["context"],
                        "suffix": after.replace("{input}", r["input"])
                        + "<|im_end|>\n<|im_start|>assistant\n",
                        "targets": r["answers"],
                        "query": r["input"],
                    }
                )
    return json.dumps(cases, ensure_ascii=False, separators=(",", ":")).encode()


def extended(model, tok, key, case, warm=False):
    if warm or case["index"] in RETEST:
        yield from measure(model, tok, key, case, warm, limit=EXTENDED)


def measure(model, tok, key, case, warm=False, *, limit=32):
    from measure_depth import trial
    from move import MODES

    pos = case["index"] % 3
    order = MODES[pos:] + MODES[:pos]
    prompts = [(case["source_id"], case["targets"], case["suffix"])]
    for r in trial(
        model, tok, key, case, warm, prompts=prompts, policies=order, limit=limit
    ):
        del r["numeric_score"]
        r["score"], r["exact"] = grade(r["response"], case["targets"])
        yield dict(
            r,
            dataset=case["dataset"],
            sample=case["index"] % COUNT,
            query=case["query"],
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    data = prepare(a.folder)
    assert __debug__ and hashlib.sha256(data).hexdigest() == INPUT
    print(INPUT)
    with a.output.open("xb") as out:
        out.write(data)
