"""配置模块 - 统一管理应用程序的常量和默认配置。"""

from dataclasses import dataclass
from typing import Final


# ============================================================================
# 图像处理常量
# ============================================================================

# 二值化阈值 (0-255)
DEFAULT_BINARY_THRESHOLD: Final[int] = 128

# 轮廓简化精度
DEFAULT_SIMPLIFY_EPSILON: Final[float] = 1.5

# 最小笔画长度(像素)
DEFAULT_MIN_STROKE_LENGTH: Final[int] = 1

# 短分支修剪长度
DEFAULT_PRUNE_LENGTH: Final[int] = 5

# 形态学膨胀大小
DEFAULT_DILATION_SIZE: Final[int] = 0

# 笔画合并距离阈值
STROKE_MERGE_DISTANCE_THRESHOLD: Final[float] = 5.0

# 端点短段过滤阈值
ENDPOINT_SHORT_SEGMENT_THRESHOLD: Final[float] = 3.0

# 分层高度阈值
MIN_LAYER_HEIGHT_THRESHOLD: Final[float] = 10.0

# 最大文本长度限制
MAX_TEXT_LENGTH: Final[int] = 100


# ============================================================================
# 字体配置
# ============================================================================

# 默认字体路径
DEFAULT_FONT_PATH: Final[str] = "msyh.ttc"

# 备用字体路径
FALLBACK_FONT_PATH: Final[str] = "arial.ttf"

# 默认字体大小
DEFAULT_FONT_SIZE: Final[int] = 100

# 文字图像填充
TEXT_IMAGE_PADDING: Final[int] = 20


# ============================================================================
# 绘图配置
# ============================================================================

@dataclass
class DrawingConfig:
    """绘图配置参数。"""
    
    # 鼠标灵敏度倍数
    sensitivity: float = 1.2
    
    # 每个点之间的延迟(秒)
    point_delay: float = 0.1
    
    # 提笔移动速度(0-100)
    lift_pen_speed: float = 40.0
    
    # 画布大小(像素)
    canvas_size: int = 500
    
    # 绘图开始前的准备时间(秒)
    drawing_preparation_time: float = 3.0
    
    # 笔画之间的延迟(秒)
    stroke_transition_delay: float = 0.1
    
    # 抬笔/落笔动作延迟(秒)
    pen_action_delay: float = 0.05
    
    # 窗口聚焦等待时间(秒)
    window_focus_wait_time: float = 0.5


# 默认绘图配置实例
DEFAULT_DRAWING_CONFIG = DrawingConfig()


# ============================================================================
# UI配置
# ============================================================================

# 主窗口默认尺寸
MAIN_WINDOW_WIDTH: Final[int] = 1000
MAIN_WINDOW_HEIGHT: Final[int] = 700

# VRChat窗口标题
VRCHAT_WINDOW_TITLE: Final[str] = "VRChat"

# 默认输入文本
DEFAULT_INPUT_TEXT: Final[str] = "你好 VRChat"

# UI控件参数范围
class UIRanges:
    """UI滑块参数范围。"""
    
    # 字体大小范围
    FONT_SIZE_MIN: Final[int] = 20
    FONT_SIZE_MAX: Final[int] = 300
    
    # 最小笔画长度范围
    MIN_STROKE_LENGTH_MIN: Final[int] = 1
    MIN_STROKE_LENGTH_MAX: Final[int] = 50
    
    # 修剪长度范围
    PRUNE_LENGTH_MIN: Final[int] = 0
    PRUNE_LENGTH_MAX: Final[int] = 30
    
    # 膨胀大小范围
    DILATION_SIZE_MIN: Final[int] = 0
    DILATION_SIZE_MAX: Final[int] = 5
    
    # 灵敏度范围
    SENSITIVITY_MIN: Final[float] = 0.1
    SENSITIVITY_MAX: Final[float] = 3.0
    
    # 延迟范围
    DELAY_MIN: Final[float] = 0.001
    DELAY_MAX: Final[float] = 2.0
    
    # 提笔速度范围
    LIFT_SPEED_MIN: Final[float] = 1.0
    LIFT_SPEED_MAX: Final[float] = 100.0
    
    # 画布大小范围
    CANVAS_SIZE_MIN: Final[int] = 100
    CANVAS_SIZE_MAX: Final[int] = 2000


# 快捷键配置
HOTKEY_START_DRAWING: Final[str] = 'f9'
HOTKEY_STOP_DRAWING: Final[str] = 'f10'


# ============================================================================
# 鼠标移动配置
# ============================================================================

# 提笔移动时每步最少像素基础值
LIFT_PEN_MIN_PIXELS_PER_STEP: Final[float] = 5.0

# 提笔移动时每步最多像素增量范围
LIFT_PEN_MAX_PIXELS_RANGE: Final[float] = 145.0

# 提笔移动最快速度阈值(100表示瞬移)
LIFT_PEN_INSTANT_SPEED_THRESHOLD: Final[float] = 100.0

# 提笔移动时的延迟(秒)
LIFT_PEN_MOVE_DELAY: Final[float] = 0.01


# ============================================================================
# 算法参数
# ============================================================================

# 8方向邻接偏移量
NEIGHBOR_OFFSETS: Final[tuple] = (
    (-1, -1), (-1, 0), (-1, 1),
    (0, -1),           (0, 1),
    (1, -1),  (1, 0),  (1, 1)
)