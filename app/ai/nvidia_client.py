
import os
import threading
import time

from app.ai import budget
from app.ai.base import ApiError, OutputTruncated, post_json
from app.ai.fallback import EmptyResponseError
from app.ai.health import limit_unit, classify, parse_wait
from app.ai.quota import GROUPS
from app.config import runtime
from app.metrics.usage import LOG

URL = "https://integrate.api.nvidia.com/v1/chat/completions"
_PACE_LOCK = threading.Lock()
_next_allowed = [0.0]


def _normalize_model(model):
    model = str(model or "").strip()
    while model.lower().startswith("nvidia/nvidia/"):
        model = model[len("nvidia/"):]
    return model


def _pace_nvidia(gap, now_fn=time.monotonic, sleep_fn=time.sleep):
    """Reserve the next send slot under a lock so concurrent requests cannot bypass the interval."""
    if gap <= 0:
        return 0.0
    with _PACE_LOCK:
        now = now_fn()
        slot = max(now, _next_allowed[0])
        _next_allowed[0] = slot + gap
        wait = slot - now
    if wait > 0:
        sleep_fn(wait)
    return wait


class NvidiaClient:
    """NVIDIA NIM client using the OpenAI-compatible chat completions API."""

    name = "nvidia"
    live = True

    def __init__(self, api_key=None):
        self.api_key = api_key if api_key is not None else os.getenv(
            "NVIDIA_API_KEY")
        self.model = _normalize_model(runtime.get(
            "provider.nvidia_model",
            "NVIDIA_MODEL",
            "nvidia/nemotron-3.5-lightning-30b-a3b",
        ))
        self.retries = 4

    @property
    def key_id(self):
        from app.ai.keys import fingerprint
        return fingerprint(self.api_key) if self.api_key else "none"

    def available(self):
        return bool(self.api_key)

    @property
    def group(self):
        return GROUPS.label("nvidia", self.key_id)

    def model_for(self, stage=None):
        return self.model

    def _tpm_limit(self, model, stage=None):
        if stage == "revise":
            return int(runtime.get(
                "provider.nvidia_revision_tpm",
                "NVIDIA_REVISION_TPM",
                0,
            ) or 0)
        return int(runtime.get(
            "provider.nvidia_tpm",
            "NVIDIA_TPM",
            0,
        ) or 0)

    def _throttle(self, model, est, stage=None):
        limit = self._tpm_limit(model, stage)
        if limit <= 0:
            return

        if est > limit:
            raise RuntimeError(
                f"Request is about {est} tokens but the configured NVIDIA "
                f"limit for '{model}' is {limit} tokens/minute. "
                "Shorten the prompt or increase NVIDIA_TPM "
                "if your account permits it."
            )

        group = self.group

        while budget.TRACKER.tokens_last(
            "nvidia", model, group=group
        ) + est > limit:
            time.sleep(min(
                60.0,
                budget.TRACKER.seconds_until(
                    "nvidia", model, est, limit, group=group
                ) or 5.0,
            ))

    def generate(self, prompt, system=None, stage=None, **opts):
        """opts: model, max_tokens, planned."""

        if not self.available():
            raise RuntimeError("NVIDIA_API_KEY not set")

        model = _normalize_model(opts.get("model") or self.model_for(stage))
        cap = opts.get("max_tokens")

        messages = (
            [{"role": "system", "content": system}]
            if system else []
        ) + [{"role": "user", "content": prompt}]

        est_in = budget.est_input_tokens(system, prompt, "nvidia")
        est = est_in + (cap or 1500)

        if not opts.get("planned"):
            self._throttle(model, est, stage=stage)
        gap = float(runtime.get("provider.nvidia_min_interval",
                    "NVIDIA_MIN_INTERVAL", 2.0) or 0.0)

        payload = {
            "model": model,
            "messages": messages,
        }

        if cap:
            payload["max_tokens"] = int(cap)

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        group = self.group

        row = {
            "provider": "nvidia",
            "model": model,
            "stage": stage,
            "key_id": self.key_id,
            "group": group,
            "est_in": est_in,
            "chars_in": len(system or "") + len(prompt or ""),
            "out_cap": cap,
        }

        rid = budget.TRACKER.reserve(
            "nvidia", model, est, group=group
        )

        t0, meta = time.time(), {}

        timeout = float(runtime.get("provider.nvidia_timeout",
                        "NVIDIA_TIMEOUT", 120.0) or 120.0)
        try:
            data = post_json(
                URL,
                payload,
                headers,
                timeout=timeout,
                retries=0 if opts.get("planned") else self.retries,
                meta=meta,
                before_attempt=lambda: _pace_nvidia(gap),
            )

            try:
                choice = data["choices"][0]
                text = choice["message"].get("content")
            except (KeyError, IndexError, TypeError, AttributeError) as e:
                raise EmptyResponseError(
                    "NVIDIA returned a malformed response structure") from e
            truncated = choice.get("finish_reason") == "length"

        except Exception as e:
            info = classify(e)

            LOG.record(
                **row,
                ok=False,
                error=f"{info['kind']}: {e}",
                duration_s=round(time.time() - t0, 2),
            )

            budget.TRACKER.settle(
                "nvidia", model, rid, 0, group=group, failed=True,
                counted=budget.request_consumes_quota(e, "nvidia"),
            )

            GROUPS.observe_from_error("nvidia", self.key_id, e)

            budget.TRACKER.note_limit_hit(
                "nvidia", model, info["kind"],
                group=self.group, unit=limit_unit(e)
            )

            raise

        u = data.get("usage") or {}

        total = u.get("total_tokens") or (
            (u.get("prompt_tokens") or 0)
            + (u.get("completion_tokens") or 0)
        )

        budget.TRACKER.settle(
            "nvidia", model, rid, total or est, group=group
        )

        h = meta.get("headers") or {}
        remaining = h.get("x-ratelimit-remaining-tokens")

        try:
            remaining_int = (
                int(float(remaining))
                if remaining not in (None, "")
                else None
            )
        except (ValueError, TypeError):
            remaining_int = None

        budget.TRACKER.headers(
            "nvidia",
            model,
            remaining_int,
            parse_wait(
                h.get("x-ratelimit-reset-tokens", ""),
                bare=True,
            ),
            group=group,
        )

        details = u.get("prompt_tokens_details") or {}

        LOG.record(
            **row,
            ok=not truncated,
            error="truncated: hit the output cap" if truncated else None,
            prompt_tokens=u.get("prompt_tokens"),
            completion_tokens=u.get("completion_tokens"),
            total_tokens=total or None,
            cached_tokens=details.get(
                "cached_tokens") or u.get("cached_tokens"),
            remaining_tokens=remaining_int,
            duration_s=round(time.time() - t0, 2),
        )

        if truncated:
            raise OutputTruncated(
                "NVIDIA stopped at the output cap; the reply is incomplete"
            )

        return text
