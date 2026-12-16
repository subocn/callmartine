#!/usr/bin/env python3
"""
Callmartine 长期开关

在对话框底部显示 Callmartine 开关状态:
    ( ● Callmartine: 开启 )  或  ( ○ Callmartine: 关闭 )

状态持久化存储在 user_prefs.json, 跨会话、跨重启保留。

使用命令行参数:
    python3 callmartine_toggle.py --on      # 开启
    python3 callmartine_toggle.py --off     # 关闭
    python3 callmartine_toggle.py           # 显示当前状态 (翻转)

命令行参数:
    --on    开启 Callmartine 模式
    --off   关闭 Callmartine 模式
    (无参数) 翻转状态 (按一下开，按一下关)
"""

import sys
import importlib.util
from pathlib import Path

_HERE = Path(__file__).resolve().parent


def _load_prefs():
    """加载 user_prefs 模块"""
    spec = importlib.util.spec_from_file_location("user_prefs", _HERE / "user_prefs.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


prefs = _load_prefs()
toggle_callmartine_mode = prefs.toggle_callmartine_mode


# ============================================================
# 1. 状态读取
# ============================================================

def is_on():
    """Callmartine 模式是否开启"""
    return bool(prefs.get_pref("callmartine_mode", False))


# ============================================================
# 2. 状态切换
# ============================================================

def toggle_on():
    """开启 Callmartine 模式"""
    prefs.set_pref("callmartine_mode", True)


def toggle_off():
    """关闭 Callmartine 模式"""
    prefs.set_pref("callmartine_mode", False)


# ============================================================
# 3. 状态翻转 (无参数时调用)
# ============================================================

def toggle_toggle():
    """翻转 Callmartine 模式 (按一下开，按一下关)"""
    return toggle_callmartine_mode()


# ============================================================
# 3. 按钮渲染
# ============================================================

def render_toggle(state=None):
    """渲染 Callmartine 开关状态"""
    if state is None:
        state = is_on()
    dot = "●" if state else "○"
    label = "开启" if state else "关闭"
    return f"( {dot} Callmartine: {label} )"


def render_dialog(state=None):
    """渲染对话框底部的完整按钮栏"""
    if state is None:
        state = is_on()
    label = "开启" if state else "关闭"
    middle = f"Auto-accept: 开启   Callmartine: {label}"
    return f"+   [model] ▾   Build ▾   ( {middle} )"


# ============================================================
# 4. 命令行入口
# ============================================================

def main(argv):
    args = argv[1:]

    if "--on" in args:
        toggle_on()
        print("Callmartine 模式已开启")

    elif "--off" in args:
        toggle_off()
        print("Callmartine 模式已关闭")

    elif "--dialog" in args:
        print(render_dialog())

    else:
        # 默认: 翻转状态 (按一下开，按一下关)
        new_state = toggle_toggle()
        print(f"Callmartine 模式已{'开启' if new_state else '关闭'}")
        print(render_toggle())


if __name__ == "__main__":
    main(sys.argv)
