from __future__ import annotations

import hashlib
import json
from collections.abc import Callable
from typing import Any

from django.core.cache import cache

REPORT_CACHE_REGISTRY_KEY = "reports:cache-registry"
DEFAULT_REPORT_CACHE_TIMEOUT = 300


class AnalyticsService:
    """Reusable cache and aggregation helpers for dashboards."""

    @staticmethod
    def cache_key(namespace: str, params: dict[str, Any] | None = None) -> str:
        serialized = json.dumps(params or {}, sort_keys=True, default=str)
        digest = hashlib.sha256(serialized.encode("utf-8")).hexdigest()[:16]
        return f"reports:{namespace}:{digest}"

    @staticmethod
    def cached_metric(
        *,
        namespace: str,
        params: dict[str, Any] | None,
        calculator: Callable[[], Any],
        timeout: int = DEFAULT_REPORT_CACHE_TIMEOUT,
    ) -> Any:
        key = AnalyticsService.cache_key(namespace, params)
        cached = cache.get(key)
        if cached is not None:
            return cached

        value = calculator()
        cache.set(key, value, timeout=timeout)
        AnalyticsService._remember_key(key)
        return value

    @staticmethod
    def invalidate_key(namespace: str, params: dict[str, Any] | None) -> None:
        cache.delete(AnalyticsService.cache_key(namespace, params))

    @staticmethod
    def invalidate_prefix(prefix: str = "reports:") -> int:
        keys = cache.get(REPORT_CACHE_REGISTRY_KEY, [])
        matching = [key for key in keys if key.startswith(prefix)]
        for key in matching:
            cache.delete(key)
        cache.set(
            REPORT_CACHE_REGISTRY_KEY,
            [key for key in keys if key not in matching],
            timeout=None,
        )
        return len(matching)

    @staticmethod
    def _remember_key(key: str) -> None:
        keys = cache.get(REPORT_CACHE_REGISTRY_KEY, [])
        if key not in keys:
            keys.append(key)
            cache.set(REPORT_CACHE_REGISTRY_KEY, keys, timeout=None)
