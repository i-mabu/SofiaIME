# 📌 Windows連携（ホットキー・前面ウィンドウ復帰・貼り付け・自動起動）
# 💡 Windows以外では何もしない安全な代用品になる

from __future__ import annotations

import os
import sys

IS_WINDOWS = os.name == "nt"

if IS_WINDOWS:
    import ctypes
    from ctypes import wintypes

    _user32 = ctypes.WinDLL("user32", use_last_error=True)
    _kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

    WM_HOTKEY = 0x0312
    VK_CONTROL = 0x11
    VK_V = 0x56
    KEYEVENTF_KEYUP = 0x0002
    INPUT_KEYBOARD = 1
    SW_RESTORE = 9

    class _KEYBDINPUT(ctypes.Structure):
        _fields_ = [
            ("wVk", wintypes.WORD),
            ("wScan", wintypes.WORD),
            ("dwFlags", wintypes.DWORD),
            ("time", wintypes.DWORD),
            ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
        ]

    class _INPUT(ctypes.Structure):
        class _U(ctypes.Union):
            _fields_ = [("ki", _KEYBDINPUT)]

        _anonymous_ = ("u",)
        _fields_ = [("type", wintypes.DWORD), ("u", _U)]


def foreground_window() -> int:
    # 💡 いま前面にあるウィンドウのハンドルを取る
    if not IS_WINDOWS:
        return 0
    return int(_user32.GetForegroundWindow() or 0)


def restore_foreground(hwnd: int) -> bool:
    # 💡 元のアプリへフォーカスを戻す
    if not IS_WINDOWS or not hwnd:
        return False
    if _user32.IsIconic(hwnd):
        _user32.ShowWindow(hwnd, SW_RESTORE)
    return bool(_user32.SetForegroundWindow(hwnd))


def send_ctrl_v() -> bool:
    # 💡 Ctrl+V を送信して貼り付ける
    if not IS_WINDOWS:
        return False
    inputs = (_INPUT * 4)()
    keys = [(VK_CONTROL, 0), (VK_V, 0),
            (VK_V, KEYEVENTF_KEYUP), (VK_CONTROL, KEYEVENTF_KEYUP)]
    for i, (vk, flags) in enumerate(keys):
        inputs[i].type = INPUT_KEYBOARD
        inputs[i].ki.wVk = vk
        inputs[i].ki.dwFlags = flags
    sent = _user32.SendInput(4, inputs, ctypes.sizeof(_INPUT))
    return sent == 4


def register_hotkey(hwnd: int, hotkey_id: int, mods: int, vk: int) -> bool:
    # 💡 グローバルホットキーを登録する
    if not IS_WINDOWS:
        return False
    return bool(_user32.RegisterHotKey(hwnd, hotkey_id, mods, vk))


def unregister_hotkey(hwnd: int, hotkey_id: int) -> None:
    if IS_WINDOWS:
        _user32.UnregisterHotKey(hwnd, hotkey_id)


def cursor_pos() -> tuple[int, int] | None:
    # 💡 マウスカーソルの位置（候補ウィンドウを近くへ出すため）
    if not IS_WINDOWS:
        return None
    point = wintypes.POINT()
    if _user32.GetCursorPos(ctypes.byref(point)):
        return (point.x, point.y)
    return None


def set_autostart(enabled: bool) -> bool:
    # 💡 HKCUのRunキーへ自動起動を登録・解除する（管理者権限不要）
    if not IS_WINDOWS:
        return False
    import winreg

    key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0,
                            winreg.KEY_SET_VALUE) as key:
            if enabled:
                exe = sys.executable
                if getattr(sys, "frozen", False):
                    command = f'"{exe}"'
                else:
                    main_py = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                           "main.py")
                    command = f'"{exe}" "{main_py}"'
                winreg.SetValueEx(key, "SofiaIME", 0, winreg.REG_SZ, command)
            else:
                try:
                    winreg.DeleteValue(key, "SofiaIME")
                except FileNotFoundError:
                    pass
        return True
    except OSError:
        return False


def autostart_enabled() -> bool:
    if not IS_WINDOWS:
        return False
    import winreg

    key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0,
                            winreg.KEY_QUERY_VALUE) as key:
            winreg.QueryValueEx(key, "SofiaIME")
            return True
    except OSError:
        return False


def acquire_single_instance(name: str = "SofiaIME_SingleInstance") -> bool:
    # 💡 二重起動を防ぐ（名前付きミューテックス）
    if not IS_WINDOWS:
        return True
    handle = _kernel32.CreateMutexW(None, False, name)
    if not handle:
        return True
    return ctypes.get_last_error() != 183  # ERROR_ALREADY_EXISTS
