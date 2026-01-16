"""Win32 鼠标控制模块 - 封装底层Windows API调用。"""

import ctypes
from typing import Tuple


# ============================================================================
# Win32 API 常量定义
# ============================================================================

INPUT_MOUSE = 0
MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004


# ============================================================================
# Win32 API 结构体定义
# ============================================================================

class POINT(ctypes.Structure):
    """Windows POINT 结构体。"""
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


class MOUSEINPUT(ctypes.Structure):
    """Windows MOUSEINPUT 结构体。"""
    _fields_ = [
        ("dx", ctypes.c_long),
        ("dy", ctypes.c_long),
        ("mouseData", ctypes.c_ulong),
        ("dwFlags", ctypes.c_ulong),
        ("time", ctypes.c_ulong),
        ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
    ]


class INPUT(ctypes.Structure):
    """Windows INPUT 结构体。"""
    _fields_ = [
        ("type", ctypes.c_ulong),
        ("mi", MOUSEINPUT),
    ]


# ============================================================================
# Win32 API 函数导入
# ============================================================================

_send_input = ctypes.windll.user32.SendInput
_get_cursor_pos = ctypes.windll.user32.GetCursorPos


# ============================================================================
# 鼠标控制函数
# ============================================================================

def _send_mouse_event(flags: int, dx: int = 0, dy: int = 0) -> None:
    """
    发送鼠标事件到Windows输入系统。
    
    Args:
        flags: 鼠标事件标志位
        dx: X轴相对移动距离
        dy: Y轴相对移动距离
    """
    extra = ctypes.c_ulong(0)
    input_struct = INPUT(
        type=INPUT_MOUSE,
        mi=MOUSEINPUT(
            dx=dx,
            dy=dy,
            mouseData=0,
            dwFlags=flags,
            time=0,
            dwExtraInfo=ctypes.pointer(extra)
        ),
    )
    _send_input(1, ctypes.pointer(input_struct), ctypes.sizeof(INPUT))


def move_cursor_relative(dx: int, dy: int) -> None:
    """
    相对移动鼠标光标。
    
    Args:
        dx: X轴相对移动距离(像素)
        dy: Y轴相对移动距离(像素)
    """
    if dx == 0 and dy == 0:
        return
    _send_mouse_event(MOUSEEVENTF_MOVE, dx=dx, dy=dy)


def press_left_button() -> None:
    """按下鼠标左键。"""
    _send_mouse_event(MOUSEEVENTF_LEFTDOWN)


def release_left_button() -> None:
    """释放鼠标左键。"""
    _send_mouse_event(MOUSEEVENTF_LEFTUP)


def get_cursor_position() -> Tuple[int, int]:
    """
    获取当前鼠标光标位置。
    
    Returns:
        (x, y): 光标的屏幕坐标
    """
    pt = POINT()
    _get_cursor_pos(ctypes.byref(pt))
    return pt.x, pt.y