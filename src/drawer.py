"""VRChat绘图器模块 - 控制鼠标模拟手写绘制。"""

import time
import threading
from math import hypot, ceil
from typing import List, Optional, Callable
import win32gui
import win32con

from .data_types import DrawingPoint, DrawingStroke
from .win32_mouse import (
    move_cursor_relative,
    press_left_button,
    release_left_button
)
from .config import (
    DrawingConfig,
    VRCHAT_WINDOW_TITLE,
    LIFT_PEN_MIN_PIXELS_PER_STEP,
    LIFT_PEN_MAX_PIXELS_RANGE,
    LIFT_PEN_INSTANT_SPEED_THRESHOLD,
    LIFT_PEN_MOVE_DELAY,
)
from .logger import setup_logger

# 设置日志记录器
logger = setup_logger(__name__)


class VRChatDrawer:
    """
    VRChat绘图器。
    
    通过控制鼠标移动和点击,在VRChat中模拟手写绘制笔画。
    使用相对鼠标移动配合误差累积来实现精确的绘图控制。
    """

    def __init__(self, config: Optional[DrawingConfig] = None):
        """
        初始化绘图器。
        
        Args:
            config: 绘图配置,不提供则使用默认配置
        """
        self._config = config or DrawingConfig()
        
        # 绘图状态
        self._is_drawing = False
        self._drawing_thread: Optional[threading.Thread] = None
        self._drawing_lock = threading.Lock()  # 线程安全锁
        
        # 当前笔画数据
        self._strokes: List[DrawingStroke] = []
        self._image_width = 0
        self._image_height = 0
        
        # 缓存的边界信息(性能优化)
        self._cached_min_y: Optional[float] = None
        self._cached_max_y: Optional[float] = None
        
        # 绘图位置状态(像素坐标)
        self._current_x_px: float = 0.0
        self._current_y_px: float = 0.0
        
        # 鼠标移动误差累积
        self._error_x: float = 0.0
        self._error_y: float = 0.0

    # ========================================================================
    # 属性访问器
    # ========================================================================

    @property
    def sensitivity(self) -> float:
        """获取鼠标灵敏度。"""
        return self._config.sensitivity

    @sensitivity.setter
    def sensitivity(self, value: float):
        """设置鼠标灵敏度倍数。"""
        self._config.sensitivity = max(0.1, value)

    @property
    def point_delay(self) -> float:
        """获取点间延迟。"""
        return self._config.point_delay

    @point_delay.setter
    def point_delay(self, value: float):
        """设置绘制点之间的延迟(秒)。"""
        self._config.point_delay = max(0.001, value)

    @property
    def lift_pen_speed(self) -> float:
        """获取提笔速度。"""
        return self._config.lift_pen_speed

    @lift_pen_speed.setter
    def lift_pen_speed(self, value: float):
        """设置提笔移动速度(0-100, 100为最快)。"""
        self._config.lift_pen_speed = max(0.0, min(100.0, value))

    @property
    def canvas_size(self) -> int:
        """获取画布大小。"""
        return self._config.canvas_size

    @canvas_size.setter
    def canvas_size(self, value: int):
        """设置画布大小(像素)。"""
        self._config.canvas_size = max(100, min(2000, value))

    @property
    def is_drawing(self) -> bool:
        """检查是否正在绘图。"""
        return self._is_drawing

    # ========================================================================
    # 公共方法
    # ========================================================================

    def set_strokes(
        self,
        strokes: List[DrawingStroke],
        width: int,
        height: int
    ) -> None:
        """
        设置要绘制的笔画数据并预计算边界。
        
        Args:
            strokes: 笔画列表
            width: 图像宽度
            height: 图像高度
        """
        self._strokes = strokes
        self._image_width = width
        self._image_height = height
        
        # 预计算边界(性能优化)
        if strokes:
            all_points = [p for stroke in strokes for p in stroke.points if stroke.points]
            if all_points:
                self._cached_min_y = min(p.y for p in all_points)
                self._cached_max_y = max(p.y for p in all_points)
            else:
                self._cached_min_y = None
                self._cached_max_y = None
        else:
            self._cached_min_y = None
            self._cached_max_y = None
        
        logger.info(f"设置笔画数据: {len(strokes)} 个笔画, 图像尺寸 {width}x{height}")

    def start_drawing(self, on_finish: Optional[Callable] = None) -> bool:
        """
        开始绘图(线程安全)。
        
        Args:
            on_finish: 绘图完成时的回调函数
            
        Returns:
            是否成功启动绘图
        """
        with self._drawing_lock:
            if self._is_drawing:
                logger.warning("绘图已在进行中")
                return False
                
            if not self._strokes:
                logger.error("没有可绘制的笔画")
                return False

            # 尝试聚焦VRChat窗口
            if not self._focus_vrchat_window():
                logger.warning("无法聚焦到VRChat窗口,继续执行...")

            self._is_drawing = True
            self._drawing_thread = threading.Thread(
                target=self._drawing_worker,
                args=(on_finish,),
                daemon=True
            )
            self._drawing_thread.start()
            logger.info("绘图线程已启动")
            return True

    def stop_drawing(self) -> None:
        """停止绘图(线程安全)。"""
        with self._drawing_lock:
            if not self._is_drawing:
                return
                
            logger.info("正在停止绘画...")
            self._is_drawing = False
        
        # 在锁外等待线程结束
        if self._drawing_thread and self._drawing_thread.is_alive():
            self._drawing_thread.join(timeout=2.0)
        
        try:
            release_left_button()
            logger.info("绘画已停止")
        except Exception as e:
            logger.error(f"停止时清理鼠标状态出错: {e}")

    # ========================================================================
    # 私有方法 - 窗口管理
    # ========================================================================

    def _focus_vrchat_window(self) -> bool:
        """
        聚焦VRChat窗口。
        
        Returns:
            是否成功聚焦
        """
        hwnd = win32gui.FindWindow(None, VRCHAT_WINDOW_TITLE)
        if not hwnd:
            return False
            
        try:
            # 如果窗口最小化,先恢复
            if win32gui.IsIconic(hwnd):
                win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
            
            # 设置为前台窗口
            win32gui.SetForegroundWindow(hwnd)
            time.sleep(self._config.window_focus_wait_time)
            
            return win32gui.GetForegroundWindow() == hwnd
            
        except Exception as e:
            logger.error(f"聚焦窗口失败: {e}")
            return False

    # ========================================================================
    # 私有方法 - 绘图逻辑
    # ========================================================================

    def _drawing_worker(self, on_finish: Optional[Callable]) -> None:
        """
        绘图工作线程。
        
        Args:
            on_finish: 完成回调函数
        """
        try:
            logger.info(f"绘图线程启动... {self._config.drawing_preparation_time}秒后开始")
            logger.info("请将VRChat画笔对准【画布中心】!")
            time.sleep(self._config.drawing_preparation_time)
            
            if not self._is_drawing:
                return

            # 初始化绘图状态
            self._initialize_drawing_state()

            # 执行绘制
            self._draw_all_strokes()

            if self._is_drawing:
                logger.info("所有笔划绘制完毕")

        except Exception as e:
            logger.exception(f"绘图过程中出现严重错误: {e}")
            
        finally:
            with self._drawing_lock:
                self._is_drawing = False
            try:
                release_left_button()
            except Exception:
                pass
            if on_finish:
                on_finish()

    def _initialize_drawing_state(self) -> None:
        """初始化绘图状态(位置、误差等)。"""
        release_left_button()
        
        # 设置起始X坐标为画布中心
        self._current_x_px = self._image_width / 2.0
        
        # 使用缓存的边界信息计算起始Y坐标(性能优化)
        if self._cached_min_y is not None and self._cached_max_y is not None:
            self._current_y_px = (self._cached_min_y + self._cached_max_y) / 2.0
        else:
            self._current_y_px = self._image_height / 2.0

        # 重置误差累积
        self._error_x = 0.0
        self._error_y = 0.0
        
        logger.debug(f"初始化绘图位置: ({self._current_x_px:.2f}, {self._current_y_px:.2f})")

    def _draw_all_strokes(self) -> None:
        """绘制所有笔画。"""
        for stroke_idx, stroke in enumerate(self._strokes):
            if not self._is_drawing or not stroke.points:
                break
            
            self._draw_single_stroke(stroke)
            
            if not self._is_drawing:
                break

    def _draw_single_stroke(self, stroke: DrawingStroke) -> None:
        """
        绘制单个笔画。
        
        Args:
            stroke: 要绘制的笔画
        """
        # 1. 提笔并移动到起点
        release_left_button()
        time.sleep(self._config.pen_action_delay)
        
        start_point = stroke.points[0]
        self._move_to_pixel_position(start_point.x, start_point.y, pen_lifted=True)
        
        if not self._is_drawing:
            return

        time.sleep(self._config.stroke_transition_delay)

        if not self._is_drawing:
            return

        # 2. 落笔
        press_left_button()
        time.sleep(self._config.pen_action_delay)

        # 3. 绘制路径
        for point in stroke.points[1:]:
            if not self._is_drawing:
                break
            self._move_to_pixel_position(point.x, point.y, pen_lifted=False)
        
        if not self._is_drawing:
            return
        
        # 4. 提笔
        release_left_button()
        time.sleep(self._config.pen_action_delay)

    def _move_to_pixel_position(
        self,
        target_x: float,
        target_y: float,
        pen_lifted: bool
    ) -> None:
        """
        移动到目标像素位置。
        
        Args:
            target_x: 目标X坐标(像素)
            target_y: 目标Y坐标(像素)
            pen_lifted: 是否处于提笔状态
        """
        if not self._is_drawing:
            return
            
        # 计算像素位移
        delta_px_x = target_x - self._current_x_px
        delta_px_y = target_y - self._current_y_px
        
        # 忽略极小位移
        if abs(delta_px_x) < 1e-5 and abs(delta_px_y) < 1e-5:
            return

        # 计算理想的鼠标移动距离(应用灵敏度)
        ideal_mouse_dx = delta_px_x * self._config.sensitivity
        ideal_mouse_dy = delta_px_y * self._config.sensitivity

        # 根据提笔状态决定移动步数
        num_steps = self._calculate_move_steps(
            ideal_mouse_dx,
            ideal_mouse_dy,
            pen_lifted
        )

        # 分步移动
        dx_per_step = ideal_mouse_dx / num_steps
        dy_per_step = ideal_mouse_dy / num_steps

        for _ in range(num_steps):
            if not self._is_drawing:
                break
            self._execute_single_move_step(dx_per_step, dy_per_step, pen_lifted)

        # 更新当前位置
        self._current_x_px = target_x
        self._current_y_px = target_y

    def _calculate_move_steps(
        self,
        mouse_dx: float,
        mouse_dy: float,
        pen_lifted: bool
    ) -> int:
        """
        计算移动需要的步数。
        
        Args:
            mouse_dx: 鼠标X方向移动距离
            mouse_dy: 鼠标Y方向移动距离
            pen_lifted: 是否处于提笔状态
            
        Returns:
            移动步数
        """
        if pen_lifted:
            # 提笔状态:根据速度设置分步移动
            if self._config.lift_pen_speed >= LIFT_PEN_INSTANT_SPEED_THRESHOLD:
                return 1
            
            total_distance = hypot(mouse_dx, mouse_dy)
            max_pixels_per_step = (
                LIFT_PEN_MIN_PIXELS_PER_STEP +
                (self._config.lift_pen_speed / 100.0) * LIFT_PEN_MAX_PIXELS_RANGE
            )
            return max(1, int(ceil(total_distance / max_pixels_per_step)))
        else:
            # 落笔状态:一步到位
            return 1

    def _execute_single_move_step(
        self,
        dx_float: float,
        dy_float: float,
        pen_lifted: bool
    ) -> None:
        """
        执行单步鼠标移动(带误差累积)。
        
        Args:
            dx_float: X方向浮点位移
            dy_float: Y方向浮点位移
            pen_lifted: 是否处于提笔状态
        """
        # 累积误差
        total_dx = dx_float + self._error_x
        total_dy = dy_float + self._error_y

        # 四舍五入到整数
        move_dx = int(round(total_dx))
        move_dy = int(round(total_dy))

        # 更新误差(未移动的小数部分)
        self._error_x = total_dx - move_dx
        self._error_y = total_dy - move_dy

        # 执行移动
        if move_dx != 0 or move_dy != 0:
            move_cursor_relative(move_dx, move_dy)

        # 根据状态延迟
        delay = LIFT_PEN_MOVE_DELAY if pen_lifted else self._config.point_delay
        time.sleep(delay)