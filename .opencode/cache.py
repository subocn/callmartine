#!/usr/bin/env python3
"""
Callmartine Source Cache Module

提供基于 workspace 的网页内容缓存功能，避免重复抓取同一 URL。
支持自动过期、大小淘汰、LRU 策略的简化版本。
"""

import os
import json
import time
import hashlib
import sys
from pathlib import Path

# Cache base directory (workspace-level)
CACHE_BASE = Path(__file__).parent / "cache"
CACHE_FILE = CACHE_BASE / "source_cache.json"

CACHE_VERSION = "1.0"
DEFAULT_TTL_DAYS = 30  # 默认生存时间30天
MAX_CACHE_SIZE_ENTRIES = 200  # 最大缓存条目数


def _get_workspace_id():
    """获取当前 workspace ID (目录名)"""
    cwd = os.environ.get("PWD", "")
    abs_path = os.path.abspath(cwd)
    parts = [p for p in abs_path.split(os.sep) if p and not p.startswith(".")][-3:]
    if parts:
        return "/".join(parts)
    return "default"


def _get_cache_path():
    """获取当前 workspace 的缓存文件路径"""
    workspace_id = _get_workspace_id()
    cache_dir = CACHE_BASE / workspace_id
    cache_dir.mkdir(parents=True, exist_ok=True)
    return cache_dir / "source_cache.json"


def _read_cache():
    """读取缓存文件"""
    try:
        if CACHE_FILE.exists():
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if data.get("version") != CACHE_VERSION:
                return {"version": CACHE_VERSION, "entries": {}}
            return data
    except (json.JSONDecodeError, IOError):
        pass
    return {"version": CACHE_VERSION, "entries": {}}


def _write_cache(data):
    """写入缓存文件"""
    try:
        CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except IOError as e:
        print(f"Warning: Failed to write cache: {e}", file=sys.stderr)


def _normalize_url(url):
    """规范化 URL"""
    from urllib.parse import urlparse, urlunparse
    parsed = urlparse(url)
    normalized = urlunparse((
        parsed.scheme,
        parsed.netloc,
        parsed.path,
        parsed.params,
        parsed.query,
        ""
    ))
    return normalized.lower()


def _entry_key(url, query=""):
    """生成缓存条目键"""
    normalized = _normalize_url(url)
    if query:
        return f"{normalized}|{hashlib.md5(query.encode()).hexdigest()[:8]}"
    return normalized


def _is_expired(entry):
    """检查缓存条目是否过期"""
    if "expires_at" not in entry:
        fetched = entry.get("fetched_at", 0)
        if fetched:
            return time.time() - fetched > DEFAULT_TTL_DAYS * 86400
    return entry.get("is_expired", False)


def _update_entry_expiry(entry):
    """更新条目过期时间"""
    fetched = entry.get("fetched_at", time.time())
    entry["expires_at"] = fetched + DEFAULT_TTL_DAYS * 86400


def get(url, query="", ttl_override=None):
    """从缓存获取内容"""
    cache = _read_cache()
    key = _entry_key(url, query)

    if key not in cache.get("entries", {}):
        return None

    entry = cache["entries"][key]

    if _is_expired(entry):
        del cache["entries"][key]
        _write_cache(cache)
        return None

    if ttl_override is not None:
        entry["expires_at"] = time.time() + (ttl_override * 86400)
    else:
        _update_entry_expiry(entry)

    entry["access_count"] = entry.get("access_count", 0) + 1

    _write_cache(cache)
    return entry


def set(url, content, title="", source="", query="", ttl_override=None):
    """将内容写入缓存"""
    cache = _read_cache()
    key = _entry_key(url, query)

    entry = {
        "version": CACHE_VERSION,
        "url": url,
        "title": title,
        "source": source,
        "content": content,
        "fetched_at": time.time(),
        "access_count": 1,
    }

    if ttl_override is not None:
        entry["expires_at"] = time.time() + (ttl_override * 86400)
    else:
        _update_entry_expiry(entry)

    cache["entries"][key] = entry

    if len(cache["entries"]) > MAX_CACHE_SIZE_ENTRIES:
        sorted_entries = sorted(
            cache["entries"].items(),
            key=lambda x: x[1].get("access_count", 0)
        )
        remove_count = max(1, len(sorted_entries) // 10)
        for i in range(remove_count):
            if sorted_entries:
                key_to_remove = sorted_entries.pop(0)[0]
                del cache["entries"][key_to_remove]

    _write_cache(cache)
    return entry


def invalidate(url=None, query=""):
    """使缓存失效"""
    cache = _read_cache()
    if url is None:
        cache["entries"] = {}
    else:
        key = _entry_key(url, query)
        if key in cache.get("entries", {}):
            del cache["entries"][key]
    _write_cache(cache)


def stats():
    """返回缓存统计信息"""
    cache = _read_cache()
    entries = cache.get("entries", {})
    total = len(entries)
    if total == 0:
        return {"total_entries": 0, "total_access": 0, "hit_rate": 0}

    total_access = sum(e.get("access_count", 0) for e in entries.values())
    now = time.time()
    expired = sum(1 for e in entries.values() if _is_expired(e))
    valid = total - expired

    avg_access = total_access / total if total > 0 else 0

    return {
        "total_entries": total,
        "valid_entries": valid,
        "expired_entries": expired,
        "total_access": total_access,
        "avg_access_per_entry": round(avg_access, 2),
    }
