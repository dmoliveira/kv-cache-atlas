"""Run a matched long-context sweep with one pinned GGUF. See README.md."""

import argparse
import ctypes as c
import hashlib
import json
import os
from pathlib import Path
from time import perf_counter_ns

import tasks

BASE = Path(__file__).resolve().parents[2]
SHA = "fa0390e7c043f89ae1847bd6682d748041a99d4ef3de0e0b27d33b6af97a8be8"
MODES = ("cpp16", "cpp8", "cpp4", "mlx")
VOCAB = 128256
BATCH = 512
REPEATS = 3


def elapsed(start):
    return round((perf_counter_ns() - start) / 1e6, 5)


def validate(path):
    if not __debug__:
        raise RuntimeError("Use Python with assertions enabled")
    with path.open("rb") as stream:
        assert hashlib.file_digest(stream, "sha256").hexdigest() == SHA, (
            "Wrong model revision"
        )


class Native:
    """Use the same GGUF vocabulary for both engines and explicit position rollback."""

    def __init__(self, path, bits, capacity):
        self.bits = bits
        self.api = c.CDLL(str(BASE / "dist/atlas_llama.dylib"))
        ip = c.POINTER(c.c_int32)
        p = c.c_char_p
        i = c.c_int
        for name, spec in {
            "open": [p, i, i],
            "close": [],
            "step": [ip, i, c.POINTER(c.c_float)],
            "encode": [p, i, ip, i],
            "text": [ip, i, p, i],
            "trim": [i],
            "stop": [i],
        }.items():
            fn = getattr(self.api, "atlas_" + name)
            fn.argtypes = spec
            fn.restype = None if name == "close" else i
        code = self.api.atlas_open(os.fsencode(path), bits, capacity)
        if code:
            raise RuntimeError(f"llama.cpp init {code}")
        self.pos = 0

    def close(self):
        self.api.atlas_close()

    def encode(self, text):
        data = text.encode()
        buf = (c.c_int32 * (len(data) + 8))()
        n = self.api.atlas_encode(data, len(data), buf, len(buf))
        assert n >= 0
        return buf[:n]

    def text(self, tokens):
        if not tokens:
            return ""
        buf = c.create_string_buffer(len(tokens) * 256)
        a = (c.c_int32 * len(tokens))(*tokens)
        n = self.api.atlas_text(a, len(tokens), buf, len(buf))
        assert 0 <= n <= len(buf)
        return buf.raw[:n].decode(errors="replace")

    def stop(self, t):
        return bool(self.api.atlas_stop(t))

    def step(self, tokens, save=None):
        a = (c.c_int32 * len(tokens))(*tokens)
        out = self.api.atlas_step(a, len(tokens), save)
        if out < 0:
            raise RuntimeError(f"llama.cpp decode {self.pos} {out}")
        self.pos += len(tokens)
        return out

    def trim(self, length):
        assert self.pos >= length
        status = self.api.atlas_trim(length)
        if status:
            raise RuntimeError(f"rollback {status}")
        self.pos = length

    def payload(self):
        # ggml Q4_0 and Q8_0 store a half-precision scale per 32 values.
        return 16 * 8 * 64 * 2 * self.pos // 32 * {16: 64, 8: 34, 4: 18}[self.bits]


def ask(runner, tok, tokens):
    ids = []
    start = perf_counter_ns()
    token = runner.step(tokens)
    first = elapsed(start)
    while not tok.stop(token):
        ids.append(token)
        if len(ids) == tasks.LIMIT:
            break
        token = runner.step([token])
    duration = elapsed(start)
    if len(ids) == tasks.LIMIT:
        # Consume the final token before attaching a follow-up, even at the cap.
        runner.step([token])
    return {
        "input_tokens": len(tokens),
        "completion_tokens": len(ids),
        "tokens": ids,
        "response": tok.text(ids),
        "stop": "cap" if len(ids) == tasks.LIMIT else "eog",
        "first_ms": first,
        "wall_ms": duration,
    }


def measure(runner, tok, prefix, size, mode, prefill_ms, setup_ms):
    length = min(size, len(prefix))
    assert runner.pos == length
    encoded = tasks.inputs(tok.encode, size, prefix)
    mem = runner.payload()
    fixed = tasks.trace(tok.encode)
    elapsed_ms = []
    for _ in range(REPEATS):
        start = perf_counter_ns()
        for t in fixed:
            runner.step([t])
        elapsed_ms.append(elapsed(start))
        runner.trim(length)
    cases = []
    for task in tasks.cards(size):
        turns = []
        for index, (question, expected) in enumerate(
            zip(task["questions"], task["answers"], strict=True)
        ):
            r = ask(runner, tok, tasks.suffix(tok.encode, question, index))
            r["correct"] = tasks.grade(r["response"], expected, task["family"])
            turns.append(r)
        cases.append(
            {
                "key": task["key"],
                "turns": turns,
                "passed": all(t["correct"] for t in turns),
            }
        )
        runner.trim(length)
    return {
        "mode": mode,
        "prefix": length,
        "digest": encoded,
        "cache_bytes": mem,
        "prefill_ms": round(prefill_ms, 4),
        "setup_ms": round(setup_ms, 4),
        "trace_ms": elapsed_ms,
        "cases": cases,
    }


def sweep(engine, tok, output, mode, maximum, short=False):
    prefix = tasks.archive(tok.encode)
    assert prefix[0] == 128000 and tok.encode(tasks.EOT) == [128009]
    # A shared short check verifies vocabulary and model alignment before timing.
    prompt = tok.encode(
        tasks.HEADER
        + "End of archive. Reply with only the number 23."
        + tasks.EOT
        + tasks.ASSISTANT
    )
    pred = engine.step(prompt)
    print("Control", mode, pred, repr(tok.text([pred])), flush=True)
    engine.trim(0)
    engine.step(prefix[:BATCH])
    for token in tasks.trace(tok.encode):
        engine.step([token])
    engine.trim(0)
    prefill_ms = 0
    with output.open("x") as dst:
        for size in tasks.SIZES:
            if size > maximum:
                break
            length = size
            if short:
                engine.trim(0)
                prefix = tasks.archive(tok.encode, short_for=size)
                length = 1024
                prefill_ms = 0
            while engine.pos < length:
                offset = engine.pos
                start = perf_counter_ns()
                engine.step(prefix[offset : offset + BATCH])
                prefill_ms += elapsed(start)
                if engine.pos % 4096 == 0:
                    print("prefix", engine.pos, round(prefill_ms), flush=True)
            policies = engine.options if mode == "mlx" else [mode]
            for policy in policies:
                start = perf_counter_ns()
                run = engine.convert(policy) if mode == "mlx" else engine
                setup_ms = elapsed(start) if run is not engine else 0
                obs = measure(run, tok, prefix, size, policy, prefill_ms, setup_ms)
                if short:
                    obs["control_for"] = size
                print(
                    policy,
                    size,
                    obs["cache_bytes"],
                    obs["trace_ms"],
                    [int(r["passed"]) for r in obs["cases"]],
                    flush=True,
                )
                print(json.dumps(obs, allow_nan=False), file=dst, flush=True)
                del run
            assert engine.pos == length


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=MODES)
    p.add_argument("gguf", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--max", type=int, choices=tasks.SIZES, default=max(tasks.SIZES))
    p.add_argument("--short", action="store_true")
    p.add_argument("--control", action="store_true")
    args = p.parse_args()
    validate(args.gguf)
    tok = Native(
        args.gguf, 0 if args.mode == "mlx" else int(args.mode[3:]), args.max + BATCH
    )
    try:
        runner = tok
        if args.mode == "mlx":
            from apple import Apple

            runner = Apple.load(args.gguf)
        if args.control:
            from array import array

            prompts = [
                tasks.HEADER + "The current year is",
                tasks.HEADER
                + "End of archive. Reply with only the number 23."
                + tasks.EOT
                + tasks.ASSISTANT,
            ]
            with args.output.open("xb") as f:
                for text in prompts:
                    buf = (c.c_float * VOCAB)()
                    pred = runner.step(tok.encode(text), buf)
                    print("Control", pred, tok.text([pred]))
                    array("f", buf).tofile(f)
                    runner.trim(0)
        else:
            sweep(runner, tok, args.output, args.mode, args.max, args.short)
    finally:
        tok.close()
