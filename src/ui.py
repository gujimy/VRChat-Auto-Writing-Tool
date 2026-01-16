"""GUI模块 - VRChat文字绘图工具的图形界面。"""

import tkinter as tk
from tkinter import ttk, messagebox
import threading
from typing import List, Optional
import keyboard

from .drawer import VRChatDrawer
from .data_types import DrawingStroke
from .vectorizer import TextVectorizer
from .config import (
    MAIN_WINDOW_WIDTH,
    MAIN_WINDOW_HEIGHT,
    UIRanges,
    HOTKEY_START_DRAWING,
    HOTKEY_STOP_DRAWING,
    DEFAULT_INPUT_TEXT,
)
from .logger import setup_logger

# 设置日志记录器
logger = setup_logger(__name__)


class TextDrawerGUI:
    """
    VRChat文字绘图工具GUI。
    
    提供图形界面用于:
    - 输入文字并生成笔画
    - 调整矢量化参数
    - 调整绘图参数
    - 预览生成的笔画
    - 控制绘图执行
    """

    def __init__(self, root: tk.Tk):
        """
        初始化GUI。
        
        Args:
            root: Tkinter根窗口
        """
        self._root = root
        self._root.title("VRChat 文字绘图工具")
        self._root.geometry(f"{MAIN_WINDOW_WIDTH}x{MAIN_WINDOW_HEIGHT}")
        
        # 核心组件
        self._vectorizer = TextVectorizer()
        self._drawer = VRChatDrawer()
        
        # 笔画数据
        self._original_strokes: List[DrawingStroke] = []
        
        # UI变量
        self._init_ui_variables()
        
        # 构建UI
        self._build_ui()
        
        # 设置热键
        self._setup_hotkeys()
        
        # 窗口关闭处理
        self._root.protocol("WM_DELETE_WINDOW", self._on_closing)

    # ========================================================================
    # 初始化方法
    # ========================================================================

    def _init_ui_variables(self) -> None:
        """初始化所有UI控制变量。"""
        # 字体参数变量
        self._font_size_var = tk.IntVar(value=self._vectorizer.font_size)
        self._min_stroke_length_var = tk.IntVar(value=self._vectorizer.min_stroke_length)
        self._prune_length_var = tk.IntVar(value=self._vectorizer.prune_length)
        self._dilation_size_var = tk.IntVar(value=self._vectorizer.dilation_size)
        
        # 绘图参数变量
        self._sensitivity_var = tk.DoubleVar(value=self._drawer.sensitivity)
        self._point_delay_var = tk.DoubleVar(value=self._drawer.point_delay)
        self._lift_pen_speed_var = tk.DoubleVar(value=self._drawer.lift_pen_speed)
        self._canvas_size_var = tk.IntVar(value=self._drawer.canvas_size)

    def _setup_hotkeys(self) -> None:
        """设置全局热键。"""
        try:
            keyboard.add_hotkey(HOTKEY_START_DRAWING, self._start_drawing, suppress=True)
            keyboard.add_hotkey(HOTKEY_STOP_DRAWING, self._stop_drawing, suppress=True)
            logger.info(f"快捷键 {HOTKEY_START_DRAWING.upper()} (开始) 和 {HOTKEY_STOP_DRAWING.upper()} (停止) 已设置")
        except Exception as e:
            logger.error(f"设置全局快捷键失败: {e}")

    # ========================================================================
    # UI构建方法
    # ========================================================================

    def _build_ui(self) -> None:
        """构建完整的用户界面。"""
        # 主布局:左右分栏
        main_paned = ttk.PanedWindow(self._root, orient=tk.HORIZONTAL)
        main_paned.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # 左侧控制面板
        control_frame = ttk.Frame(main_paned, width=350)
        main_paned.add(control_frame, weight=1)

        # 右侧预览面板
        preview_frame = ttk.LabelFrame(main_paned, text="预览", width=600)
        main_paned.add(preview_frame, weight=3)

        # 构建控制面板内容
        self._build_control_panel(control_frame)
        
        # 构建预览画布
        self._build_preview_panel(preview_frame)

    def _build_control_panel(self, parent: ttk.Frame) -> None:
        """
        构建左侧控制面板。
        
        Args:
            parent: 父容器
        """
        # 1. 文字输入区
        self._build_text_input_section(parent)
        
        # 2. 字体设置区
        self._build_font_settings_section(parent)
        
        # 3. 绘图参数区
        self._build_drawing_settings_section(parent)
        
        # 4. 执行控制区
        self._build_execution_section(parent)
        
        # 5. 状态栏
        self._status_label = ttk.Label(
            parent,
            text="就绪",
            relief=tk.SUNKEN,
            anchor=tk.W
        )
        self._status_label.pack(fill=tk.X, side=tk.BOTTOM, pady=5)

    def _build_text_input_section(self, parent: ttk.Frame) -> None:
        """构建文字输入区。"""
        section = ttk.LabelFrame(parent, text="1. 输入文字", padding=10)
        section.pack(fill=tk.X, pady=5)
        
        self._text_input = tk.Text(section, height=3, width=30)
        self._text_input.pack(fill=tk.X, pady=5)
        self._text_input.insert("1.0", DEFAULT_INPUT_TEXT)
        
        ttk.Button(
            section,
            text="生成笔画",
            command=self._generate_strokes
        ).pack(fill=tk.X, pady=5)

    def _build_font_settings_section(self, parent: ttk.Frame) -> None:
        """构建字体设置区。"""
        section = ttk.LabelFrame(parent, text="2. 字体设置", padding=10)
        section.pack(fill=tk.X, pady=5)
        
        self._create_parameter_slider(
            section,
            "字体大小:",
            self._font_size_var,
            UIRanges.FONT_SIZE_MIN,
            UIRanges.FONT_SIZE_MAX
        )
        
        self._create_parameter_slider(
            section,
            "最小笔画长度:",
            self._min_stroke_length_var,
            UIRanges.MIN_STROKE_LENGTH_MIN,
            UIRanges.MIN_STROKE_LENGTH_MAX
        )
        
        self._create_parameter_slider(
            section,
            "去除分叉力度:",
            self._prune_length_var,
            UIRanges.PRUNE_LENGTH_MIN,
            UIRanges.PRUNE_LENGTH_MAX
        )
        
        self._create_parameter_slider(
            section,
            "笔画连接力度:",
            self._dilation_size_var,
            UIRanges.DILATION_SIZE_MIN,
            UIRanges.DILATION_SIZE_MAX
        )

    def _build_drawing_settings_section(self, parent: ttk.Frame) -> None:
        """构建绘图参数区。"""
        section = ttk.LabelFrame(parent, text="3. 绘画参数", padding=10)
        section.pack(fill=tk.X, pady=5)
        
        self._create_parameter_slider(
            section,
            "绘画灵敏度:",
            self._sensitivity_var,
            UIRanges.SENSITIVITY_MIN,
            UIRanges.SENSITIVITY_MAX,
            is_float=True
        )
        
        self._create_parameter_slider(
            section,
            "点间延迟 (s):",
            self._point_delay_var,
            UIRanges.DELAY_MIN,
            UIRanges.DELAY_MAX,
            is_float=True,
            resolution=0.001
        )
        
        self._create_parameter_slider(
            section,
            "提笔速度 (%):",
            self._lift_pen_speed_var,
            UIRanges.LIFT_SPEED_MIN,
            UIRanges.LIFT_SPEED_MAX
        )
        
        self._create_parameter_slider(
            section,
            "画布大小 (px):",
            self._canvas_size_var,
            UIRanges.CANVAS_SIZE_MIN,
            UIRanges.CANVAS_SIZE_MAX
        )

    def _build_execution_section(self, parent: ttk.Frame) -> None:
        """构建执行控制区。"""
        section = ttk.LabelFrame(parent, text="4. 执行", padding=10)
        section.pack(fill=tk.X, pady=5)
        
        ttk.Button(
            section,
            text=f"开始绘画 ({HOTKEY_START_DRAWING.upper()})",
            command=self._start_drawing
        ).pack(fill=tk.X, pady=2)
        
        ttk.Button(
            section,
            text=f"停止绘画 ({HOTKEY_STOP_DRAWING.upper()})",
            command=self._stop_drawing
        ).pack(fill=tk.X, pady=2)

    def _build_preview_panel(self, parent: ttk.LabelFrame) -> None:
        """构建预览画布。"""
        self._preview_canvas = tk.Canvas(parent, bg='white')
        self._preview_canvas.pack(fill=tk.BOTH, expand=True)

    def _create_parameter_slider(
        self,
        parent: ttk.Frame,
        label_text: str,
        variable: tk.Variable,
        min_value: float,
        max_value: float,
        is_float: bool = False,
        resolution: Optional[float] = None
    ) -> None:
        """
        创建参数调节滑块。
        
        Args:
            parent: 父容器
            label_text: 标签文字
            variable: 绑定的变量
            min_value: 最小值
            max_value: 最大值
            is_float: 是否为浮点数
            resolution: 精度(用于浮点数)
        """
        frame = ttk.Frame(parent)
        frame.pack(fill=tk.X, pady=2)
        
        # 标签
        ttk.Label(frame, text=label_text, width=12).pack(side=tk.LEFT)
        
        # 值显示标签
        value_label = ttk.Label(frame, text="", width=6)
        value_label.pack(side=tk.RIGHT)
        
        # 更新标签的回调
        def update_value_label(*args):
            val = variable.get()
            if is_float:
                value_label.config(text=f"{val:.3f}")
            else:
                value_label.config(text=f"{int(val)}")

        variable.trace_add("write", update_value_label)
        
        # 滑块
        scale = ttk.Scale(
            frame,
            from_=min_value,
            to=max_value,
            variable=variable,
            orient=tk.HORIZONTAL
        )
        
        if resolution:
            scale.config(command=lambda v: variable.set(round(float(v), 3)))
        
        scale.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        
        # 初始化标签
        update_value_label()

    # ========================================================================
    # 笔画生成方法
    # ========================================================================

    def _generate_strokes(self) -> None:
        """生成笔画(用户点击按钮时调用)。"""
        text = self._text_input.get("1.0", tk.END).strip()
        if not text:
            messagebox.showwarning("提示", "请输入文字")
            return
        
        self._status_label.config(text="正在生成笔画...")
        self._root.update()
        
        # 更新矢量化器参数
        self._update_vectorizer_parameters()
        
        # 在后台线程生成
        threading.Thread(
            target=self._generate_strokes_worker,
            args=(text,),
            daemon=True
        ).start()

    def _update_vectorizer_parameters(self) -> None:
        """从UI变量更新矢量化器参数。"""
        self._vectorizer.font_size = self._font_size_var.get()
        self._vectorizer.min_stroke_length = self._min_stroke_length_var.get()
        self._vectorizer.prune_length = self._prune_length_var.get()
        self._vectorizer.dilation_size = self._dilation_size_var.get()

    def _generate_strokes_worker(self, text: str) -> None:
        """
        生成笔画的工作线程。
        
        Args:
            text: 要生成的文字
        """
        strokes = self._vectorizer.process_text(text)
        self._root.after(0, self._on_strokes_generated, strokes)

    def _on_strokes_generated(self, strokes: Optional[List[DrawingStroke]]) -> None:
        """
        笔画生成完成回调。
        
        Args:
            strokes: 生成的笔画列表
        """
        if strokes is None:
            self._status_label.config(text="生成失败")
            messagebox.showerror("错误", "生成笔画失败")
            return
            
        self._original_strokes = strokes
        self._drawer.set_strokes(
            strokes,
            self._vectorizer.image_width,
            self._vectorizer.image_height
        )
        
        point_count = sum(len(stroke.points) for stroke in strokes)
        self._status_label.config(
            text=f"生成完成: {len(strokes)} 笔画, {point_count} 点"
        )
        self._draw_preview()

    # ========================================================================
    # 预览绘制方法
    # ========================================================================

    def _draw_preview(self) -> None:
        """在预览画布上绘制笔画。"""
        self._preview_canvas.delete("all")
        
        if not self._original_strokes:
            return

        all_points = [
            point
            for stroke in self._original_strokes
            for point in stroke.points
        ]
        
        if not all_points:
            return

        # 计算边界
        min_x = min(p.x for p in all_points)
        max_x = max(p.x for p in all_points)
        min_y = min(p.y for p in all_points)
        max_y = max(p.y for p in all_points)
        
        image_width = max_x - min_x
        image_height = max_y - min_y
        
        canvas_width = self._preview_canvas.winfo_width()
        canvas_height = self._preview_canvas.winfo_height()
        
        # 等待画布初始化
        if canvas_width <= 1:
            self._root.after(100, self._draw_preview)
            return

        # 计算缩放比例和偏移
        if image_width > 0 and image_height > 0:
            scale = min(
                (canvas_width - 20) / image_width,
                (canvas_height - 20) / image_height
            )
        else:
            scale = 1
        
        offset_x = (canvas_width - image_width * scale) / 2 - min_x * scale
        offset_y = (canvas_height - image_height * scale) / 2 - min_y * scale

        # 绘制所有笔画
        for stroke in self._original_strokes:
            if len(stroke.points) > 1:
                scaled_points = [
                    (p.x * scale + offset_x, p.y * scale + offset_y)
                    for p in stroke.points
                ]
                self._preview_canvas.create_line(
                    scaled_points,
                    fill='black',
                    width=2
                )

    # ========================================================================
    # 绘图控制方法
    # ========================================================================

    def _start_drawing(self) -> None:
        """开始绘画。"""
        if not self._original_strokes:
            messagebox.showwarning("提示", "请先生成笔画")
            return
            
        # 更新绘图器参数
        self._update_drawer_parameters()
        
        self._status_label.config(text="准备绘画... 3秒后开始")
        self._drawer.start_drawing(
            on_finish=lambda: self._status_label.config(text="绘画完成")
        )

    def _update_drawer_parameters(self) -> None:
        """从UI变量更新绘图器参数。"""
        self._drawer.sensitivity = self._sensitivity_var.get()
        self._drawer.point_delay = self._point_delay_var.get()
        self._drawer.lift_pen_speed = self._lift_pen_speed_var.get()
        self._drawer.canvas_size = self._canvas_size_var.get()

    def _stop_drawing(self) -> None:
        """停止绘画。"""
        self._drawer.stop_drawing()
        self._status_label.config(text="已停止")

    # ========================================================================
    # 窗口关闭方法
    # ========================================================================

    def _on_closing(self) -> None:
        """窗口关闭时的清理工作。"""
        logger.info("正在关闭应用程序...")
        
        # 先停止绘图
        if self._drawer.is_drawing:
            self._stop_drawing()
            # 等待绘图线程结束
            if hasattr(self._drawer, '_drawing_thread') and self._drawer._drawing_thread:
                logger.info("等待绘图线程结束...")
                self._drawer._drawing_thread.join(timeout=3.0)
        
        # 清理热键
        try:
            keyboard.unhook_all_hotkeys()
            logger.info("热键清理完成")
        except Exception as e:
            logger.error(f"清理热键失败: {e}")
        
        # 销毁窗口
        try:
            self._root.destroy()
            logger.info("应用程序已关闭")
        except Exception as e:
            logger.error(f"销毁窗口失败: {e}")


def main():
    """主函数:创建并运行GUI应用。"""
    root = tk.Tk()
    app = TextDrawerGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()