"""Compare the full-vocabulary logits from the two --control runs."""

import argparse
import json
import math
from array import array
from pathlib import Path

VOCAB = 128256


def read(path):
    values = array("f")
    values.frombytes(path.read_bytes())
    assert len(values) == 2 * VOCAB and all(map(math.isfinite, values))
    return values[:VOCAB], values[VOCAB:]


def compare(native, apple):
    for a, b in zip(read(native), read(apple), strict=True):
        left, right = (
            sorted(range(VOCAB), key=v.__getitem__, reverse=True)[:10] for v in (a, b)
        )
        distance = [abs(x - y) for x, y in zip(a, b, strict=True)]
        norm = math.sqrt(math.fsum(x * x for x in a) * math.fsum(y * y for y in b))
        yield {
            "tokens": VOCAB,
            "cpp_top": left[0],
            "mlx_top": right[0],
            "common_top10": len(set(left) & set(right)),
            "cosine": round(
                math.fsum(x * y for x, y in zip(a, b, strict=True)) / norm, 7
            ),
            "mean_abs": round(math.fsum(distance) / VOCAB, 6),
            "max_abs": round(max(distance), 6),
        }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("native", type=Path)
    p.add_argument("apple", type=Path)
    args = p.parse_args()
    print(json.dumps(list(compare(args.native, args.apple)), indent=2))
