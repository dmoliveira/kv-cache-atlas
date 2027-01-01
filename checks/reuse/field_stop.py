"""Post hoc replay of a closed numeric field for these two Qwen tokenizers."""

import re

FIELD = re.compile(r"^:? \*\*([0-9]{7}|[0-9],[0-9]{3},[0-9]{3})\*\*")


def boundary(text, tokens):
    """Return the first complete field and its token cost without consulting gold."""
    match = FIELD.match(text)
    if not match:
        return None, len(tokens)
    # A digit occupies one token here. The closing token can include two newlines.
    head = [25] if text.startswith(":") else []
    head.append(3070)
    head.extend(11 if c == "," else 15 + int(c) for c in match[1])
    n = len(head)
    assert tokens[:n] == head and tokens[n] in (334, 56177)
    return match[1].replace(",", ""), n + 1


def audit_boundary(tok, row):
    """Check the streaming decision against actual decoder output on CPU."""
    tokens = row["tokens"]
    value, n = boundary(row["response"], tokens)
    for k in range(1, len(tokens) + 1):
        match = FIELD.match(tok.decode(tokens[:k], skip_special_tokens=False))
        if match:
            assert k == n and match[1].replace(",", "") == value
            return
    assert value is None and n == len(tokens)


def replay(row):
    value, cost = boundary(row["response"], row["tokens"])
    return {
        "field_value": value,
        "replay_tokens": cost,
        "field_correct": int(value == row["target"]),
    }
