#!/usr/bin/env python3
"""
Callmartine User Preferences Module

Provides persistent user preference storage across sessions.
Stored at workspace-level: ~/.opencode/cfg/<workspace_name>/user_prefs.json
"""

import os
import json
import sys
from pathlib import Path

# Config base directory (workspace-level, relative to this module)
CONFIG_BASE = Path(__file__).resolve().parent / "cfg"
CONFIG_FILE = CONFIG_BASE / "user_prefs.json"

CONFIG_VERSION = "1.0"
DEFAULT_PREFS = {
    "language": "auto",  # auto | zh | en | bilingual
    "theme": "balanced",  # academic | concise | data_driven | balanced
    "quota": {
        "monthly_pages": 100,
        "daily_pages": 20
    },
    "preferred_sources": ["baidu_百科", "wikipedia"],
    "output_format": "standard",  # standard | detailed | compact
    "notifications": {
        "enable_deep_mode": True,
        "show_cache_status": True
    },
    # 常驻开关: 开启后每轮对话默认走 /callmartine
    "callmartine_mode": False,
    "interface": {
        # 是否在 Paseo 输入框上方显示 Callmartine 开关胶囊
        "show_toggle_button": True
    }
}


def _get_workspace_id():
    """获取当前 workspace ID (目录名)"""
    cwd = os.environ.get("PWD", "")
    abs_path = os.path.abspath(cwd)
    parts = [p for p in abs_path.split(os.sep) if p and not p.startswith(".")][-3:]
    if parts:
        return "/".join(parts)
    return "default"


def _get_config_path():
    """获取当前 workspace 的配置文件路径"""
    workspace_id = _get_workspace_id()
    config_dir = CONFIG_BASE / workspace_id
    config_dir.mkdir(parents=True, exist_ok=True)
    return config_dir / "user_prefs.json"


def _read_config():
    """读取配置文件"""
    try:
        if CONFIG_FILE.exists():
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                return _get_default_config()
            # 容忍缺失/不同的 version 字段 (其他工具写出的文件也要能读),
            # 用默认项补齐缺失的配置键
            prefs = _merge_dicts(DEFAULT_PREFS, data.get("preferences", {}))
            data["preferences"] = prefs
            return data
    except (json.JSONDecodeError, IOError):
        pass
    return _get_default_config()


def _write_config(data):
    """写入配置文件"""
    try:
        CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except IOError as e:
        print(f"Warning: Failed to write config: {e}", file=sys.stderr)


def _get_default_config():
    """获取默认配置"""
    return {
        "version": CONFIG_VERSION,
        "updated": __import__("datetime").datetime.now().isoformat(),
        "preferences": DEFAULT_PREFS.copy()
    }


def _set_nested_dict(d, keys, value):
    """在嵌套字典 d 中设置值, keys 是字符串列表"""
    target = d
    for k in keys[:-1]:
        if k not in target:
            target[k] = {}
        target = target[k]
    target[keys[-1]] = value


def _get_nested_dict(d, keys):
    """从嵌套字典 d 中获取值, keys 是字符串列表"""
    target = d
    for k in keys:
        if k not in target:
            return None
        target = target[k]
    return target


def _key_to_list(key):
    """将点号分隔的键转换为列表"""
    return [k.strip() for k in key.split(".")]


def _list_to_key(keys_list):
    """将键列表转换为点号分隔的字符串"""
    return ".".join(keys_list)


def get_pref(key, default=None):
    """
    获取单个配置项
    
    参数:
        key: 配置键，支持点号分隔的嵌套键，如 "quota.monthly_pages"
        default: 默认值
    
    返回:
        配置值
    """
    config = _read_config()
    prefs = config.get("preferences", {})
    
    keys = _key_to_list(key)
    value = prefs
    try:
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        return value
    except (KeyError, TypeError):
        return default


def set_pref(key, value):
    """
    设置单个配置项
    
    参数:
        key: 配置键，支持点号分隔的嵌套键，如 "quota.daily_pages"
        value: 配置值
    """
    config = _read_config()
    prefs = config.get("preferences", {})
    keys = _key_to_list(key)
    
    # 在嵌套字典中设置值
    _set_nested_dict(prefs, keys, value)
    
    config["preferences"] = prefs
    config["updated"] = __import__("datetime").datetime.now().isoformat()
    _write_config(config)


def update_prefs(prefs_dict):
    """
    批量更新配置
    
    参数:
        prefs_dict: 配置字典，可以是嵌套结构也可以是带点号的键值对
    """
    config = _read_config()
    existing = config.get("preferences", {})
    
    # Normalize: convert any dot-notation keys to nested dict structure
    normalized = {}
    for k, v in prefs_dict.items():
        keys = _key_to_list(k)
        _set_nested_dict(normalized, keys, v)
    
    # Merge with existing
    merged = _merge_dicts(existing, normalized)
    config["preferences"] = merged
    config["updated"] = __import__("datetime").datetime.now().isoformat()
    _write_config(config)


def _merge_dicts(base, update):
    """递归合并两个字典, update 的值会覆盖 base 中同键的值"""
    result = base.copy()
    for k, v in update.items():
        if k in result and isinstance(result[k], dict) and isinstance(v, dict):
            result[k] = _merge_dicts(result[k], v)
        else:
            result[k] = v
    return result


def toggle_pref(key, default=False):
    """
    翻转一个布尔配置项并持久化

    参数:
        key: 配置键, 如 "callmartine_mode"
        default: 当前值为空时的初始值

    返回:
        翻转后的新值
    """
    current = get_pref(key, default)
    new_value = not bool(current)
    set_pref(key, new_value)
    return new_value


def toggle_callmartine_mode():
    """
    切换 Callmartine 常驻模式 (长期开关)

    开启后, 新对话默认加载 callmartine skill;
    状态持久化到 user_prefs.json, 重启后仍保留。

    返回:
        翻转后的新状态 (True = 开启)
    """
    return toggle_pref("callmartine_mode", default=False)


def reset_pref():
    """重置为默认配置"""
    config = _get_default_config()
    _write_config(config)


def list_pref():
    """列出所有配置"""
    config = _read_config()
    return config.get("preferences", {})


def validate_pref(key, value):
    """验证配置值的有效性，返回修正后的值"""
    default_val = get_pref(key)
    if default_val is None:
        return value
    
    # 验证 quota.daily_pages: 必须是正整数
    if "quota.daily_pages" in key and not isinstance(value, int) and not isinstance(value, float):
        return default_val
    if isinstance(value, float) and value < 0:
        return default_val
    
    # 验证 theme: 必须在有效选项中
    if "theme" in key:
        valid_themes = ["academic", "concise", "data_driven", "balanced"]
        if value not in valid_themes:
            return default_val
    
    # 验证 language: 必须在有效选项中
    if "language" in key:
        valid_langs = ["auto", "zh", "en", "bilingual"]
        if value not in valid_langs:
            return default_val
    
    return value


# 导出的函数
__all__ = [
    "get_pref", "set_pref", "update_prefs", "reset_pref",
    "list_pref", "validate_pref", "toggle_pref", "toggle_callmartine_mode"
]
