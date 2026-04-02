from __future__ import annotations

import json
import time
from typing import Any
from urllib.error import HTTPError
from urllib import request

from bilifighter.config import GLMConfig


class GLMClient:
    def __init__(self, config: GLMConfig) -> None:
        self.config = config
        self._last_request_at = 0.0

    def _wait_min_interval(self) -> None:
        now = time.time()
        elapsed = now - self._last_request_at
        remain = self.config.min_request_interval_sec - elapsed
        if remain > 0:
            time.sleep(remain)

    @staticmethod
    def _retry_after_seconds(exc: HTTPError) -> float | None:
        header = exc.headers.get("Retry-After") if exc.headers else None
        if not header:
            return None
        try:
            return float(header)
        except ValueError:
            return None

    def chat(self, model: str, messages: list[dict[str, Any]], temperature: float = 0.3) -> str:
        if not self.config.api_key:
            raise ValueError("GLM API key 未配置，请在配置文件 glm.api_key 中填写")
        payload = json.dumps(
            {
                "model": model,
                "messages": messages,
                "temperature": temperature,
            }
        ).encode("utf-8")
        req = request.Request(
            url=f"{self.config.base_url.rstrip('/')}/chat/completions",
            data=payload,
            method="POST",
            headers={
                "Authorization": f"Bearer {self.config.api_key}",
                "Content-Type": "application/json",
            },
        )
        last_exc: Exception | None = None
        for attempt in range(self.config.max_retries + 1):
            self._wait_min_interval()
            try:
                with request.urlopen(req, timeout=self.config.timeout_sec) as resp:
                    self._last_request_at = time.time()
                    text = resp.read().decode("utf-8")
                data = json.loads(text)
                return data["choices"][0]["message"]["content"]
            except HTTPError as exc:
                last_exc = exc
                if exc.code != 429 or attempt >= self.config.max_retries:
                    break
                retry_after = self._retry_after_seconds(exc)
                backoff = retry_after if retry_after is not None else self.config.retry_backoff_sec * (2**attempt)
                time.sleep(backoff)
            except Exception as exc:
                last_exc = exc
                break
        if isinstance(last_exc, HTTPError) and last_exc.code == 429:
            raise ValueError("GLM API 限流（429），已自动重试仍失败，请稍后重试或调大重试间隔") from last_exc
        if last_exc is not None:
            raise last_exc
        raise RuntimeError("GLM API 调用失败：未知错误")
