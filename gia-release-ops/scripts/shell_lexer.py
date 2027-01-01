"""Linear-time O(n) shell command tokenizer and recursive wrapper unwrapper.

Behavior:
    Segments shell commands in O(n) time without backtracking regular expressions,
    emits > and >> redirection operators, strips leading KEY=VALUE and env/npx
    prefixes, and recursively unwraps nested shell wrappers up to depth 3 while
    failing closed on -EncodedCommand obfuscation.
"""

from __future__ import annotations

from pathlib import Path

__all__ = ("MAX_CMD_LEN", "MAX_DEPTH", "tokenize_command", "unwrap_segments")

MAX_CMD_LEN, MAX_DEPTH = 65536, 3
_SHELL_STEMS = {"powershell", "pwsh", "cmd", "bash", "sh", "invoke-expression", "iex"}
_PREFIX_WRAPPERS = {"env", "command", "exec", "npx", "pnpx", "bunx"}


def tokenize_command(command: str) -> list[list[str]]:
    """Segment a shell command into lowercase token lists in O(n) time, emitting > and >>."""
    if len(command) > MAX_CMD_LEN:
        raise ValueError("Command exceeds maximum safety length.")
    segs: list[list[str]] = []
    cur, buf, quote, i, n = [], [], None, 0, len(command)
    while i < n:
        ch = command[i]
        if quote is not None:
            quote = None if ch == quote else quote
            if ch != quote and quote is not None:
                buf.append(ch)
            i += 1
            continue
        if ch in ("'", '"'):
            quote = ch
        elif ch in (" ", "\t", "\r"):
            if buf:
                cur.append("".join(buf).lower())
                buf.clear()
        elif ch == ">":
            if buf:
                cur.append("".join(buf).lower())
                buf.clear()
            op = ">>" if (i + 1 < n and command[i + 1] == ">") else ">"
            cur.append(op)
            i += len(op)
            continue
        elif ch in (";", "\n", "|", "&"):
            if buf:
                cur.append("".join(buf).lower())
                buf.clear()
            if cur:
                segs.append(list(cur))
                cur.clear()
        else:
            buf.append(ch)
        i += 1
    if quote is not None:
        raise ValueError("Unterminated string literal in shell command.")
    if buf:
        cur.append("".join(buf).lower())
    if cur:
        segs.append(cur)
    return segs


def _strip_prefixes(seg: list[str]) -> list[str]:
    """Strip leading KEY=VALUE assignments and env/npx/pnpx prefix wrappers."""
    idx = 0
    while idx < len(seg):
        tok, stem = seg[idx], Path(seg[idx].replace("\\", "/")).stem.lower()
        if "=" in tok and not tok.startswith("-") and tok.index("=") > 0:
            idx += 1
        elif stem in _PREFIX_WRAPPERS:
            idx += 1
            while idx < len(seg) and seg[idx] in ("-y", "--yes", "--quiet", "-q"):
                idx += 1
        else:
            break
    return seg[idx:]


def unwrap_segments(command: str, depth: int = 0) -> list[list[str]]:
    """Tokenize and recursively unwrap shell eval wrappers up to MAX_DEPTH, rejecting -EncodedCommand."""
    if depth > MAX_DEPTH:
        raise ValueError("Nested shell evaluation depth exceeds safety ceiling.")
    out: list[list[str]] = []
    for raw_seg in tokenize_command(command):
        seg = _strip_prefixes(raw_seg)
        if not seg:
            continue
        if any(t.startswith(("-enc", "/enc")) for t in seg[1:]):
            raise ValueError("Encoded shell commands (-EncodedCommand) are prohibited by boundary guard.")
        out.append(seg)
        stem = Path(seg[0].replace("\\", "/")).stem.lower()
        if stem in _SHELL_STEMS:
            if stem in ("invoke-expression", "iex") and len(seg) >= 2:
                out.extend(unwrap_segments(" ".join(seg[1:]), depth + 1))
            for idx, tok in enumerate(seg[1:], 1):
                if tok in ("-c", "/c", "-command") and idx + 1 < len(seg):
                    out.extend(unwrap_segments(" ".join(seg[idx + 1 :]), depth + 1))
                    break
    return out
