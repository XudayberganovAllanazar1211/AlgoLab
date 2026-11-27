"""Output comparison. Works on bytes so invalid UTF-8 output cannot crash the judge."""


def _lines(data: bytes):
    lines = [line.rstrip() for line in data.replace(b"\r\n", b"\n").split(b"\n")]
    while lines and not lines[-1]:
        lines.pop()
    return lines


def _float_equal(a: bytes, b: bytes, eps=1e-6):
    try:
        x, y = float(a), float(b)
    except ValueError:
        return a == b
    if x != x or y != y:  # NaN never matches
        return False
    return abs(x - y) <= eps * max(1.0, abs(y))


def check(output: bytes, expected: bytes, mode: str = "tokens") -> bool:
    if mode == "lines":
        return _lines(output) == _lines(expected)
    out_tokens, exp_tokens = output.split(), expected.split()
    if len(out_tokens) != len(exp_tokens):
        return False
    if mode == "float":
        return all(_float_equal(a, b) for a, b in zip(out_tokens, exp_tokens))
    return out_tokens == exp_tokens
