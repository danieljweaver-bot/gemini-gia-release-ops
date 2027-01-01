"""INV-01 pre-egress currency/secret scrubber and RLock Vertex audit budget meter (BUILD-04).

Behavior:
    Enforces L#40/L#60 currency token scrubbing (preserving uppercase ISO FX pairs
    such as USD/JPY and EUR/USD, while redacting $ amounts, USD phrases, and dollars),
    closed and truncated PEM/API key and L#62 billing-ID redaction, LLM01 XML
    neutralization, and finite RLock Vertex credit metering across thinking tokens.
"""

from __future__ import annotations

import math, re, threading
from typing import Any

__all__ = (
    "BudgetExhaustedError", "VertexAuditBudgetMeter",
    "neutralize_untrusted_xml", "scrub_inv01_payload",
)

_XML_TAG_RE = re.compile(r"</?\s*untrusted_evidence\b[^>]*>", re.IGNORECASE)
_PEM_RE = re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----(?:[\s\S]*?-----END [A-Z0-9 ]*PRIVATE KEY-----|[\s\S]*)")
_KEY_RE = re.compile(r"(?:sk-ant-[A-Za-z0-9_-]{8,}|AIza[0-9A-Za-z_-]{35}|ghp_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{20,}|ya29\.[A-Za-z0-9._-]{16,})")
_BILLING_RE = re.compile(r"\b[0-9A-F]{6}-[0-9A-F]{6}-[0-9A-F]{6}\b", re.IGNORECASE)
_DOLLAR_RE = re.compile(r"\$\s*\d[\d,]*(?:\.\d+)?|\b\d[\d,]*(?:\.\d+)?\s+dollars?\b", re.IGNORECASE)
_USD_NUM_PRE_RE = re.compile(r"\b\d[\d,]*(?:\.\d+)?(?:\s+|\s*/\s*)(?<!\b[A-Z]{3}/)[Uu][Ss][Dd]\b(?!/[A-Z]{3}\b)")
_USD_NUM_POST_RE = re.compile(r"(?<!\b[A-Z]{3}/)\b[Uu][Ss][Dd]\b(?!/[A-Z]{3}\b)[\s:=-]*\d[\d,]*(?:\.\d+)?")
_USD_PHRASE_RE = re.compile(r"(?:\b(?:[Pp][Ee][Rr]|[Ii][Nn])(?:\s+|\s*/\s*))?(?<!\b[A-Z]{3}/)\b[Uu][Ss][Dd]\b(?!/[A-Z]{3}\b)")


class BudgetExhaustedError(RuntimeError):
    """Raised when headless SDK audit spend reaches the Leader-approved Vertex cap."""


def neutralize_untrusted_xml(raw_text: str) -> str:
    """Escape embedded <untrusted_evidence> tags so untrusted outputs cannot break XML framing."""
    return _XML_TAG_RE.sub("[escaped_untrusted_evidence_tag]", str(raw_text or ""))


def scrub_inv01_payload(raw_text: str, wrap_xml: bool = True) -> str:
    """Redact PEM/API keys, L#62 billing IDs, and L#40/L#60 USD amounts while preserving ISO FX pairs."""
    cleaned = _PEM_RE.sub("[REDACTED_KEY]", neutralize_untrusted_xml(raw_text))
    for rx, repl in ((_KEY_RE, "[REDACTED_KEY]"), (_BILLING_RE, "[REDACTED_BILLING_ID]"), (_DOLLAR_RE, "[REDACTED_USD]"), (_USD_NUM_PRE_RE, "[REDACTED_USD]"), (_USD_NUM_POST_RE, "[REDACTED_USD]"), (_USD_PHRASE_RE, "[REDACTED_USD]")):
        cleaned = rx.sub(repl, cleaned)
    return f"<untrusted_evidence>\n{cleaned}\n</untrusted_evidence>" if wrap_xml else cleaned


def _pos_float(val: Any, name: str) -> float:
    """Validate val is a finite positive non-bool float."""
    if isinstance(val, bool) or not isinstance(val, (int, float)) or not math.isfinite(float(val)) or float(val) <= 0.0:
        raise ValueError(f"Invalid {name}: expected positive finite number.")
    return float(val)


def _nonneg_int(val: Any, name: str) -> int:
    """Validate val is a non-negative non-bool integer."""
    if val is None:
        return 0
    if isinstance(val, bool) or not isinstance(val, int) or val < 0:
        raise ValueError(f"Invalid {name}: expected non-negative integer.")
    return val


class VertexAuditBudgetMeter:
    """Thread-safe RLock meter pricing prompt, cached, candidate, and thinking tokens against a USD cap."""

    def __init__(self, warn_usd: float = 5.0, cap_usd: float = 10.0, error_reserve_usd: float = 0.05, max_zero_failures: int = 3) -> None:
        """Initialize budget thresholds (default 5.00 USD soft warn, 10.00 USD hard cutoff)."""
        self.warn_usd, self.cap_usd = _pos_float(warn_usd, "warn_usd"), _pos_float(cap_usd, "cap_usd")
        self.error_reserve_usd = _pos_float(error_reserve_usd, "error_reserve_usd")
        if self.cap_usd < self.warn_usd or isinstance(max_zero_failures, bool) or not isinstance(max_zero_failures, int) or max_zero_failures < 1:
            raise ValueError("Invalid VertexAuditBudgetMeter cap/failure thresholds.")
        self.max_zero_failures, self._lock, self._spend_usd = max_zero_failures, threading.RLock(), 0.0
        self._prompt_toks = self._cached_toks = self._cand_toks = self._thought_toks = self._zero_failures = 0

    def can_start_turn(self) -> tuple[bool, str]:
        """Return (allowed, reason) before dispatching a model turn under shared RLock."""
        with self._lock:
            if self._spend_usd >= self.cap_usd:
                return False, f"Vertex audit budget exhausted ({self._spend_usd:.4f} >= {self.cap_usd:.2f} USD)."
            if self._zero_failures >= self.max_zero_failures:
                return False, f"Halted after {self._zero_failures} consecutive zero-usage error turns."
            return True, "OK"

    def record_usage(self, usage: Any = None, failed: bool = False) -> dict[str, Any]:
        """Price UsageMetadata (including thoughts_token_count) or debit error reserve on 0-token failure."""
        g = (lambda k: _nonneg_int(usage.get(k, 0) if isinstance(usage, dict) else getattr(usage, k, 0), k)) if usage is not None else (lambda _: 0)
        p_tok, raw_c, o_tok, t_tok = g("prompt_token_count"), g("cached_content_token_count"), g("candidates_token_count"), g("thoughts_token_count")
        c_tok = min(raw_c, p_tok)
        with self._lock:
            if failed or (p_tok + o_tok + t_tok) == 0:
                self._zero_failures += 1
                self._spend_usd += self.error_reserve_usd
            else:
                self._zero_failures = 0
                self._spend_usd += ((p_tok - c_tok) * 1.50 + c_tok * 0.15 + (o_tok + t_tok) * 7.50) / 1_000_000.0
                self._prompt_toks, self._cached_toks = self._prompt_toks + p_tok, self._cached_toks + c_tok
                self._cand_toks, self._thought_toks = self._cand_toks + o_tok, self._thought_toks + t_tok
            return self.snapshot()

    def snapshot(self) -> dict[str, Any]:
        """Return an atomic point-in-time copy of token counters and warn/cutoff flags."""
        with self._lock:
            return {
                "spend_usd": round(self._spend_usd, 6), "warn_usd": self.warn_usd, "cap_usd": self.cap_usd,
                "warn_triggered": self._spend_usd >= self.warn_usd, "exhausted": self._spend_usd >= self.cap_usd,
                "prompt_tokens": self._prompt_toks, "cached_tokens": self._cached_toks,
                "candidates_tokens": self._cand_toks, "thoughts_tokens": self._thought_toks,
                "zero_usage_failures": self._zero_failures,
            }
