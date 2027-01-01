"""Deterministic long-context workload. The model's code is never executed."""

import ast
import hashlib
import json
import operator
import random
import re

SIZES = (8192, 16384, 32768, 65536)
DEPTHS = (10, 50, 95)
NAMES = (
    "alder",
    "pearl",
    "birch",
    "cherry",
    "plum",
    "apple",
    "spruce",
    "lime",
    "pine",
    "elm",
    "oak",
    "maple",
)
CODES = (372, 846, 519, 684, 235, 967, 718, 452, 863, 291, 647, 358)
KINDS = (
    "early",
    "middle",
    "late",
    "arithmetic",
    "combine",
    "linear",
    "square",
    "update",
    "recall",
)
CHASE = 24
LIMIT = 24
INPUTS = (-5, -1, 0, 1, 3, 8, 13)
EOT = "<|eot_id|>"
ASSISTANT = "<|start_header_id|>assistant<|end_header_id|>\n\n"
USER = "<|start_header_id|>user<|end_header_id|>\n\n"
HEADER = (
    "<|begin_of_text|><|start_header_id|>system<|end_header_id|>\n\n"
    "Follow the user's final instructions. Return only the requested number or expression. "
    "Do not explain your answer."
    + EOT
    + USER
    + "Here is the shipping archive. Each named depot has one access code. "
    "Other shipment rows are background information.\n"
)


def digest(data):
    return hashlib.sha256(
        json.dumps(data, separators=(",", ":"), ensure_ascii=True).encode()
    ).hexdigest()


def anchors(size):
    start = SIZES.index(size) * 3
    return [
        (size * d // 100, NAMES[start + i], CODES[start + i])
        for i, d in enumerate(DEPTHS)
    ]


def archive(encode, short_for=None):
    """One growing prefix. Insert records by exact token index after tokenization."""
    rng = random.Random(489)
    filler = "".join(
        f"Shipment {i:04d} carried {rng.randrange(2, 80)} boxes of {rng.choice(['paper', 'books', 'tools', 'towels', 'cups', 'cables'])} to bay {rng.randrange(1, 51)}.\n"
        for i in range(5000)
    )
    tokens = encode(HEADER) + encode(filler)
    assert len(tokens) > max(SIZES)
    end = len(encode(HEADER))
    if short_for:
        tokens = tokens[:1024]
        records = [
            (1024 * d // 100, name, code)
            for d, (_, name, code) in zip(DEPTHS, anchors(short_for), strict=True)
        ]
    else:
        records = sorted(row for size in SIZES for row in anchors(size))
    for pos, name, code in records:
        record = encode(
            f"\nIMPORTANT. The access code for the {name} depot is {code}.\n"
        )
        assert end <= pos
        end = pos + len(record)
        assert end <= len(tokens)
        tokens[pos:end] = record
    return tokens[: max(SIZES)]


def cards(size):
    """Same task keys across lengths, with new records and answers at each stop."""
    records = anchors(size)
    tasks = []
    for i, (pos, name, code) in enumerate(records):
        tasks.append(
            {
                "key": KINDS[i],
                "family": "Retrieval",
                "depth": DEPTHS[i],
                "position": pos,
                "questions": [
                    f"What is the access code for the {name} depot? Reply with only the three digits."
                ],
                "answers": [str(code)],
            }
        )
    left, right = records[0], records[2]
    tasks.extend(
        [
            {
                "key": "arithmetic",
                "family": "Reasoning",
                "questions": [
                    "A van has 6 boxes of 4 books each. It delivers 9 books. How many books remain? Reply with only the number."
                ],
                "answers": ["15"],
            },
            {
                "key": "combine",
                "family": "Reasoning",
                "questions": [
                    f"Add the two access codes for the {left[1]} and {right[1]} depots. Reply with only the sum as a number."
                ],
                "answers": [str(left[2] + right[2])],
            },
            {
                "key": "linear",
                "family": "Python",
                "questions": [
                    "Write a Python expression that doubles x and then adds 3. Return only the expression in x. No assignment or markdown."
                ],
                "answers": ["2*x+3"],
            },
            {
                "key": "square",
                "family": "Python",
                "questions": [
                    "Write a Python expression for the square of the difference between x and 2. Return only the expression in x. No assignment or markdown."
                ],
                "answers": ["(x-2)**2"],
            },
            {
                "key": "update",
                "family": "Conversation",
                "questions": [
                    "Our meeting room is 428. Remember it. Reply with just the room number.",
                    "Correction. The meeting moved to room 751. Which room should we go to now? Reply with just the number.",
                ],
                "answers": ["428", "751"],
            },
            {
                "key": "recall",
                "family": "Conversation",
                "questions": [
                    "My original locker number is 362. Remember it. Reply with just the locker number.",
                    "My new locker number is 947. What was my ORIGINAL locker number? Reply with just the number.",
                ],
                "answers": ["362", "362"],
            },
        ]
    )
    assert tuple(t["key"] for t in tasks) == KINDS
    return tasks


def suffix(encode, q, index):
    before = "\n\nEnd of archive.\n\n" if not index else EOT + USER
    return encode(before + q + EOT + ASSISTANT)


def trace(encode):
    seq = encode(
        "\nReview the shipment register. Count each separate row once, then check the information for the last depot and return just the requested number.\n"
    )
    assert len(seq) >= CHASE
    return seq[:CHASE]


def inputs(encode, size, prefix):
    qs = [
        [suffix(encode, q, i) for i, q in enumerate(card["questions"])]
        for card in cards(size)
    ]
    return digest([prefix[:size], qs, trace(encode)])


def value(node, x):
    """Interpret a small integer grammar. Refuse names other than x and all calls."""
    if isinstance(node, ast.Name) and node.id == "x":
        return x
    if (
        isinstance(node, ast.Constant)
        and type(node.value) is int
        and abs(node.value) <= 1000
    ):
        return node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        return value(node.operand, x) * (-1 if isinstance(node.op, ast.USub) else 1)
    if isinstance(node, ast.BinOp):
        a, b = value(node.left, x), value(node.right, x)
        op = type(node.op)
        if op is ast.Pow and 0 <= b <= 3:
            answer = a**b
        elif op in (ast.Add, ast.Sub, ast.Mult):
            answer = {
                ast.Add: operator.add,
                ast.Sub: operator.sub,
                ast.Mult: operator.mul,
            }[op](a, b)
        else:
            raise ValueError
        if abs(answer) <= 10**8:
            return answer
    raise ValueError


def grade(text, expected, family):
    s = text.strip()
    if family != "Python":
        return bool(re.fullmatch(re.escape(expected) + r"[.]?", s))
    if not s or len(s) > 128 or not re.fullmatch(r"[x0-9 +*()\-]+", s):
        return False
    try:
        actual = ast.parse(s, mode="eval").body
        oracle = ast.parse(expected, mode="eval").body
        return all(value(actual, x) == value(oracle, x) for x in INPUTS)
    except (ValueError, SyntaxError, RecursionError):
        return False
