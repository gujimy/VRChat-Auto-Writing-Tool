"""文字矢量化模块 - 将文字转换为可绘制的笔画路径。"""

from math import hypot
from typing import List, Optional
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from skimage.morphology import skeletonize

from .data_types import DrawingPoint, DrawingStroke
from .config import (
    DEFAULT_BINARY_THRESHOLD,
    DEFAULT_SIMPLIFY_EPSILON,
    DEFAULT_MIN_STROKE_LENGTH,
    DEFAULT_PRUNE_LENGTH,
    DEFAULT_DILATION_SIZE,
    DEFAULT_FONT_PATH,
    FALLBACK_FONT_PATH,
    DEFAULT_FONT_SIZE,
    TEXT_IMAGE_PADDING,
    STROKE_MERGE_DISTANCE_THRESHOLD,
    ENDPOINT_SHORT_SEGMENT_THRESHOLD,
    NEIGHBOR_OFFSETS,
    MIN_LAYER_HEIGHT_THRESHOLD,
    MAX_TEXT_LENGTH,
)
from .logger import setup_logger

# 设置日志记录器
logger = setup_logger(__name__)


class TextVectorizer:
    """
    文字矢量化处理器。
    
    将输入的文字转换为骨架化的笔画路径,用于模拟手写绘制。
    处理流程:
    1. 文字渲染为图像
    2. 二值化处理
    3. 可选的形态学操作(膨胀)
    4. 骨架化提取中心线
    5. 修剪短分支
    6. 路径追踪
    7. 轮廓简化
    8. 笔画排序和合并
    """

    def __init__(self):
        """初始化矢量化器,设置默认参数。"""
        # 图像处理参数
        self._binary_threshold = DEFAULT_BINARY_THRESHOLD
        self._simplify_epsilon = DEFAULT_SIMPLIFY_EPSILON
        self._min_stroke_length = DEFAULT_MIN_STROKE_LENGTH
        self._prune_length = DEFAULT_PRUNE_LENGTH
        self._dilation_size = DEFAULT_DILATION_SIZE
        
        # 字体参数
        self._font_path = DEFAULT_FONT_PATH
        self._font_size = DEFAULT_FONT_SIZE
        
        # 图像尺寸(在处理后更新)
        self._image_width = 0
        self._image_height = 0

    # ========================================================================
    # 属性访问器
    # ========================================================================

    @property
    def binary_threshold(self) -> int:
        """获取二值化阈值。"""
        return self._binary_threshold

    @binary_threshold.setter
    def binary_threshold(self, value: int):
        """设置二值化阈值 (0-255)。"""
        self._binary_threshold = max(0, min(255, value))

    @property
    def simplify_epsilon(self) -> float:
        """获取轮廓简化精度。"""
        return self._simplify_epsilon

    @simplify_epsilon.setter
    def simplify_epsilon(self, value: float):
        """设置轮廓简化精度 (值越大简化越多)。"""
        self._simplify_epsilon = max(0.1, value)

    @property
    def min_stroke_length(self) -> int:
        """获取最小笔画长度。"""
        return self._min_stroke_length

    @min_stroke_length.setter
    def min_stroke_length(self, value: int):
        """设置最小笔画长度 (点数)。"""
        self._min_stroke_length = max(1, value)

    @property
    def prune_length(self) -> int:
        """获取修剪长度。"""
        return self._prune_length

    @prune_length.setter
    def prune_length(self, value: int):
        """设置短分支修剪长度。"""
        self._prune_length = max(0, value)

    @property
    def dilation_size(self) -> int:
        """获取膨胀核大小。"""
        return self._dilation_size

    @dilation_size.setter
    def dilation_size(self, value: int):
        """设置形态学膨胀核大小 (用于连接断裂笔画)。"""
        self._dilation_size = max(0, value)

    @property
    def font_path(self) -> str:
        """获取字体文件路径。"""
        return self._font_path

    @font_path.setter
    def font_path(self, value: str):
        """设置字体文件路径。"""
        self._font_path = value

    @property
    def font_size(self) -> int:
        """获取字体大小。"""
        return self._font_size

    @font_size.setter
    def font_size(self, value: int):
        """设置字体大小 (像素)。"""
        self._font_size = max(10, value)

    @property
    def image_width(self) -> int:
        """获取最后处理图像的宽度。"""
        return self._image_width

    @property
    def image_height(self) -> int:
        """获取最后处理图像的高度。"""
        return self._image_height

    # ========================================================================
    # 公共方法
    # ========================================================================

    def text_to_image(self, text: str) -> np.ndarray:
        """
        将文字渲染为灰度图像数组。
        
        Args:
            text: 要渲染的文字
            
        Returns:
            灰度图像的numpy数组
            
        Raises:
            ValueError: 如果文本为空或过长
        """
        # 输入验证
        if not text or not text.strip():
            raise ValueError("文本不能为空")
        
        if len(text) > MAX_TEXT_LENGTH:
            raise ValueError(f"文本长度不能超过{MAX_TEXT_LENGTH}个字符")
        
        logger.info(f"开始渲染文字: '{text}' (字体大小: {self._font_size})")
        
        # 尝试加载字体
        font = self._load_font()

        # 计算文字尺寸
        text_bbox = self._calculate_text_bounds(text, font)
        text_width = text_bbox[2] - text_bbox[0]
        text_height = text_bbox[3] - text_bbox[1]
        
        # 创建带填充的图像
        image_width = text_width + TEXT_IMAGE_PADDING * 2
        image_height = text_height + TEXT_IMAGE_PADDING * 2

        # 创建白底图像并绘制黑色文字
        image = Image.new('L', (image_width, image_height), 255)
        draw = ImageDraw.Draw(image)
        draw.text(
            (TEXT_IMAGE_PADDING, TEXT_IMAGE_PADDING - text_bbox[1]),
            text,
            font=font,
            fill=0
        )

        return np.array(image)

    def process_array(self, gray_image: np.ndarray) -> Optional[List[DrawingStroke]]:
        """
        处理灰度图像数组,提取绘图笔画。
        
        Args:
            gray_image: 灰度图像数组
            
        Returns:
            笔画列表,失败返回None
        """
        try:
            if gray_image is None:
                return None

            # 确保是灰度图
            if len(gray_image.shape) > 2:
                gray_image = cv2.cvtColor(gray_image, cv2.COLOR_BGR2GRAY)

            self._image_height, self._image_width = gray_image.shape[:2]

            # 1. 二值化 (反转:黑色文字变为白色前景)
            _, binary_image = cv2.threshold(
                gray_image,
                self._binary_threshold,
                255,
                cv2.THRESH_BINARY_INV
            )

            # 2. 可选的膨胀操作 (连接断裂笔画)
            if self._dilation_size > 0:
                kernel = np.ones((self._dilation_size, self._dilation_size), np.uint8)
                binary_image = cv2.dilate(binary_image, kernel, iterations=1)

            # 转换为0-1二值图像供骨架化使用
            binary_image = (binary_image == 255).astype(np.uint8)
            
            # 3. 骨架化
            skeleton = skeletonize(binary_image).astype(np.uint8) * 255

            # 4. 修剪短分支
            if self._prune_length > 0:
                skeleton = self._prune_skeleton_spurs(skeleton)

            # 5. 提取笔画路径
            raw_strokes = self._extract_stroke_paths(skeleton)
            
            if not raw_strokes:
                return []

            # 6. 简化笔画
            simplified_strokes = self._simplify_strokes(raw_strokes)
            
            if not simplified_strokes:
                return []

            # 7. 排序笔画 (贪心TSP)
            sorted_strokes = self._sort_strokes_greedy_tsp(simplified_strokes)

            # 8. 合并相近笔画
            merged_strokes = self._merge_nearby_strokes(sorted_strokes)

            return merged_strokes

        except (ValueError, cv2.error) as e:
            logger.error(f"图像处理失败: {e}")
            return None
        except IOError as e:
            logger.error(f"文件IO错误: {e}")
            return None
        except Exception as e:
            logger.exception(f"未预期的错误: {e}")
            raise

    def process_text(self, text: str) -> Optional[List[DrawingStroke]]:
        """
        处理文字,直接返回笔画列表。
        
        Args:
            text: 要处理的文字
            
        Returns:
            笔画列表,失败返回None
        """
        image = self.text_to_image(text)
        return self.process_array(image)

    # ========================================================================
    # 私有辅助方法
    # ========================================================================

    def _load_font(self) -> ImageFont.FreeTypeFont:
        """
        加载字体,失败时使用备用字体。
        
        Returns:
            PIL字体对象
        """
        try:
            return ImageFont.truetype(self._font_path, self._font_size)
        except IOError:
            try:
                logger.warning(f"字体 '{self._font_path}' 未找到,尝试使用备用字体")
                return ImageFont.truetype(FALLBACK_FONT_PATH, self._font_size)
            except IOError:
                logger.warning(f"备用字体 '{FALLBACK_FONT_PATH}' 也未找到,使用默认字体")
                return ImageFont.load_default()

    def _calculate_text_bounds(self, text: str, font: ImageFont.FreeTypeFont) -> tuple:
        """
        计算文字的边界框。
        
        Args:
            text: 要计算的文字
            font: 使用的字体
            
        Returns:
            (left, top, right, bottom) 边界框坐标
        """
        dummy_img = Image.new('RGB', (1, 1))
        draw = ImageDraw.Draw(dummy_img)
        return draw.textbbox((0, 0), text, font=font)

    def _prune_skeleton_spurs(self, skeleton: np.ndarray) -> np.ndarray:
        """
        修剪骨架上的短分支(毛刺)。
        
        Args:
            skeleton: 骨架图像
            
        Returns:
            修剪后的骨架
        """
        pruned = skeleton.copy()
        rows, cols = pruned.shape
        
        # 迭代修剪端点
        num_passes = self._prune_length // 2
        
        for _ in range(num_passes):
            endpoints = self._find_skeleton_endpoints(pruned)
            
            if not endpoints:
                break
                
            for y, x in endpoints:
                pruned[y, x] = 0
                
        return pruned

    def _find_skeleton_endpoints(self, skeleton: np.ndarray) -> List[tuple]:
        """
        查找骨架的端点 (只有1个邻居的点)。
        
        Args:
            skeleton: 骨架图像
            
        Returns:
            端点坐标列表
        """
        endpoints = []
        rows, cols = skeleton.shape
        
        for y in range(rows):
            for x in range(cols):
                if skeleton[y, x] > 0:
                    if self._count_neighbors(y, x, skeleton) == 1:
                        endpoints.append((y, x))
        
        return endpoints

    def _count_neighbors(self, y: int, x: int, image: np.ndarray) -> int:
        """
        统计某点的8邻域内非零像素数量。
        
        Args:
            y: 点的Y坐标
            x: 点的X坐标
            image: 图像数组
            
        Returns:
            邻居数量
        """
        rows, cols = image.shape
        count = 0
        
        for dy, dx in NEIGHBOR_OFFSETS:
            ny, nx = y + dy, x + dx
            if 0 <= ny < rows and 0 <= nx < cols:
                if image[ny, nx] > 0:
                    count += 1
        
        return count

    def _extract_stroke_paths(self, skeleton: np.ndarray) -> List[DrawingStroke]:
        """
        从骨架图像提取笔画路径。
        
        Args:
            skeleton: 骨架图像
            
        Returns:
            原始笔画列表
        """
        visited_mask = np.zeros_like(skeleton, dtype=bool)
        raw_strokes: List[DrawingStroke] = []
        rows, cols = skeleton.shape

        for y in range(rows):
            for x in range(cols):
                if skeleton[y, x] > 0 and not visited_mask[y, x]:
                    path_points = self._trace_path_from_point(
                        y, x, skeleton, visited_mask
                    )
                    if len(path_points) >= self._min_stroke_length:
                        raw_strokes.append(DrawingStroke(points=path_points))

        return raw_strokes

    def _trace_path_from_point(
        self,
        start_y: int,
        start_x: int,
        skeleton: np.ndarray,
        visited_mask: np.ndarray
    ) -> List[DrawingPoint]:
        """
        从起点追踪一条路径。
        
        Args:
            start_y: 起始Y坐标
            start_x: 起始X坐标
            skeleton: 骨架图像
            visited_mask: 访问标记数组
            
        Returns:
            路径点列表
        """
        path_points = []
        rows, cols = skeleton.shape
        current_y, current_x = start_y, start_x
        
        # 方向向量(用于优先保持方向连续性)
        last_dy, last_dx = 0, 0

        while True:
            if visited_mask[current_y, current_x]:
                break
                
            visited_mask[current_y, current_x] = True
            path_points.append(DrawingPoint(x=float(current_x), y=float(current_y)))
            
            # 查找下一个点
            next_point = self._find_next_path_point(
                current_y, current_x, last_dy, last_dx, skeleton, visited_mask
            )
            
            if next_point is None:
                break
                
            current_y, current_x, last_dy, last_dx = next_point
            
        return path_points

    def _find_next_path_point(
        self,
        y: int,
        x: int,
        last_dy: int,
        last_dx: int,
        skeleton: np.ndarray,
        visited_mask: np.ndarray
    ) -> Optional[tuple]:
        """
        查找路径的下一个点,优先保持方向连续性。
        
        Args:
            y: 当前Y坐标
            x: 当前X坐标
            last_dy: 上一步Y方向
            last_dx: 上一步X方向
            skeleton: 骨架图像
            visited_mask: 访问标记数组
            
        Returns:
            (next_y, next_x, dy, dx) 或 None
        """
        rows, cols = skeleton.shape
        directions = list(NEIGHBOR_OFFSETS)
        
        # 按方向连续性排序 (最大化点积)
        if last_dy != 0 or last_dx != 0:
            directions.sort(key=lambda d: -(d[0] * last_dy + d[1] * last_dx))

        for dy, dx in directions:
            next_y, next_x = y + dy, x + dx
            if 0 <= next_y < rows and 0 <= next_x < cols:
                if skeleton[next_y, next_x] > 0 and not visited_mask[next_y, next_x]:
                    return (next_y, next_x, dy, dx)
        
        return None

    def _simplify_strokes(self, strokes: List[DrawingStroke]) -> List[DrawingStroke]:
        """
        简化笔画,减少点数。
        
        Args:
            strokes: 原始笔画列表
            
        Returns:
            简化后的笔画列表
        """
        simplified_strokes: List[DrawingStroke] = []
        
        for stroke in strokes:
            # 使用OpenCV的轮廓近似算法
            contour = np.array(
                [[p.x, p.y] for p in stroke.points]
            ).reshape((-1, 1, 2)).astype(np.int32)
            
            simplified_contour = cv2.approxPolyDP(
                contour,
                self._simplify_epsilon,
                False
            )
            
            simplified_points = [
                DrawingPoint(float(p[0][0]), float(p[0][1]))
                for p in simplified_contour
            ]
            
            # 过滤端点短段
            simplified_points = self._filter_endpoint_short_segments(simplified_points)

            if len(simplified_points) > 1:
                simplified_strokes.append(DrawingStroke(points=simplified_points))

        return simplified_strokes

    def _filter_endpoint_short_segments(
        self,
        points: List[DrawingPoint]
    ) -> List[DrawingPoint]:
        """
        过滤端点处的短段。
        
        Args:
            points: 点列表
            
        Returns:
            过滤后的点列表
        """
        if len(points) <= 2:
            return points
        
        # 过滤起始短段
        if len(points) > 2:
            p0, p1 = points[0], points[1]
            if hypot(p0.x - p1.x, p0.y - p1.y) < ENDPOINT_SHORT_SEGMENT_THRESHOLD:
                points = points[1:]
        
        # 过滤末尾短段
        if len(points) > 2:
            p_last, p_prev = points[-1], points[-2]
            if hypot(p_last.x - p_prev.x, p_last.y - p_prev.y) < ENDPOINT_SHORT_SEGMENT_THRESHOLD:
                points = points[:-1]
        
        return points

    def _sort_strokes_greedy_tsp(
        self,
        strokes: List[DrawingStroke]
    ) -> List[DrawingStroke]:
        """
        使用高级分层TSP算法排序笔画,优化绘制顺序。
        
        策略:
        1. 按Y坐标将笔画分层(上、中、下)
        2. 每层内使用改进的贪心TSP,考虑:
           - 距离成本
           - Y方向偏好(从上到下)
           - 方向一致性(流畅连接)
        3. 层间按从上到下顺序连接
        
        Args:
            strokes: 未排序的笔画列表
            
        Returns:
            排序后的笔画列表
        """
        if not strokes:
            return []
        
        # 分层排序
        layered_strokes = self._layer_strokes(strokes)
        sorted_strokes: List[DrawingStroke] = []
        
        # 逐层处理
        for layer in layered_strokes:
            layer_sorted = self._sort_strokes_within_layer(layer)
            sorted_strokes.extend(layer_sorted)
        
        return sorted_strokes
    
    def _layer_strokes(
        self,
        strokes: List[DrawingStroke],
        num_layers: int = 3
    ) -> List[List[DrawingStroke]]:
        """
        按Y坐标将笔画分层。
        
        Args:
            strokes: 笔画列表
            num_layers: 分层数量
            
        Returns:
            分层后的笔画列表
        """
        if not strokes:
            return []
        
        # 计算Y坐标范围
        min_y = min(s.average_y for s in strokes)
        max_y = max(s.average_y for s in strokes)
        
        if max_y - min_y < MIN_LAYER_HEIGHT_THRESHOLD:  # 范围太小,不分层
            return [strokes]
        
        # 计算层边界
        layer_height = (max_y - min_y) / num_layers
        layers = [[] for _ in range(num_layers)]
        
        for stroke in strokes:
            layer_idx = min(
                int((stroke.average_y - min_y) / layer_height),
                num_layers - 1
            )
            layers[layer_idx].append(stroke)
        
        # 过滤空层
        return [layer for layer in layers if layer]
    
    def _sort_strokes_within_layer(
        self,
        strokes: List[DrawingStroke]
    ) -> List[DrawingStroke]:
        """
        在单个层内排序笔画,从左到右绘制。
        
        Args:
            strokes: 层内笔画列表
            
        Returns:
            排序后的笔画列表
        """
        if not strokes:
            return []
        
        if len(strokes) == 1:
            return strokes
        
        sorted_strokes: List[DrawingStroke] = []
        remaining_strokes = strokes.copy()
        
        # 从最左侧的笔画开始(优先考虑左侧,从左到右绘制)
        def start_priority(stroke: DrawingStroke) -> float:
            """计算起始笔画的优先级(值越小优先级越高)"""
            # 主要按X坐标排序(从左到右),Y坐标作为次要排序
            return stroke.average_x * 2.0 + stroke.average_y * 0.3
        
        remaining_strokes.sort(key=start_priority)
        current_stroke = remaining_strokes.pop(0)
        sorted_strokes.append(current_stroke)

        # 贪心选择下一笔画
        while remaining_strokes:
            best_idx, should_reverse = self._find_next_optimal_stroke_left_to_right(
                current_stroke, remaining_strokes
            )

            next_stroke = remaining_strokes.pop(best_idx)
            
            if should_reverse:
                next_stroke.points.reverse()

            sorted_strokes.append(next_stroke)
            current_stroke = next_stroke

        return sorted_strokes

    def _find_next_optimal_stroke_left_to_right(
        self,
        current_stroke: DrawingStroke,
        strokes: List[DrawingStroke]
    ) -> tuple:
        """
        使用从左到右的评分系统查找下一个最优笔画。
        
        综合考虑:
        1. 距离成本 - 最小化移动距离
        2. X方向偏好 - 优先选择右侧笔画(从左到右)
        3. 方向一致性 - 保持书写流畅性
        4. 入口/出口点优化 - 选择最佳连接方式
        
        Args:
            current_stroke: 当前笔画
            strokes: 候选笔画列表
            
        Returns:
            (stroke_index, should_reverse)
        """
        best_idx = -1
        min_score = float('inf')
        should_reverse = False
        
        from_point = current_stroke.end_point

        for i, stroke in enumerate(strokes):
            # 测试两种连接方式
            scores = []
            
            # 1. 连接到起点(正向)
            start = stroke.points[0]
            dist_to_start = hypot(
                start.x - from_point.x,
                start.y - from_point.y
            )
            
            # X方向惩罚(鼓励向右绘制,从左到右)
            x_penalty = max(0, from_point.x - start.x) * 0.3  # 惩罚向左的笔画
            
            # 方向一致性奖励
            direction_bonus = 0
            if len(current_stroke.points) >= 2:
                consistency = current_stroke.direction_consistency_with(stroke)
                direction_bonus = -consistency * 5.0  # 负号:一致性高则减分
            
            score_to_start = dist_to_start + x_penalty + direction_bonus
            scores.append((score_to_start, False))
            
            # 2. 连接到终点(反向)
            end = stroke.points[-1]
            dist_to_end = hypot(
                end.x - from_point.x,
                end.y - from_point.y
            )
            
            x_penalty = max(0, from_point.x - end.x) * 0.3
            
            # 反向连接时需要创建临时反转笔画计算方向一致性
            direction_bonus = 0
            if len(current_stroke.points) >= 2:
                # 简化:使用终点到起点的方向作为反向方向
                reversed_dx = start.x - end.x
                reversed_dy = start.y - end.y
                reversed_len = hypot(reversed_dx, reversed_dy)
                if reversed_len > 1e-6:
                    reversed_dir = (reversed_dx / reversed_len, reversed_dy / reversed_len)
                    curr_dir = current_stroke.direction_vector
                    consistency = curr_dir[0] * reversed_dir[0] + curr_dir[1] * reversed_dir[1]
                    direction_bonus = -consistency * 5.0
            
            score_to_end = dist_to_end + x_penalty + direction_bonus
            scores.append((score_to_end, True))
            
            # 选择最佳连接方式
            best_score, best_reverse = min(scores, key=lambda x: x[0])
            
            if best_score < min_score:
                min_score = best_score
                best_idx = i
                should_reverse = best_reverse

        return best_idx, should_reverse

    def _merge_nearby_strokes(
        self,
        strokes: List[DrawingStroke]
    ) -> List[DrawingStroke]:
        """
        合并距离较近的连续笔画。
        
        Args:
            strokes: 排序后的笔画列表
            
        Returns:
            合并后的笔画列表
        """
        if not strokes:
            return []
        
        merged_strokes: List[DrawingStroke] = []
        current_merged = strokes[0]
        
        for next_stroke in strokes[1:]:
            last_point = current_merged.points[-1]
            next_start = next_stroke.points[0]
            distance = hypot(next_start.x - last_point.x, next_start.y - last_point.y)
            
            if distance < STROKE_MERGE_DISTANCE_THRESHOLD:
                # 合并到当前笔画
                current_merged.points.extend(next_stroke.points)
            else:
                # 保存当前笔画并开始新笔画
                merged_strokes.append(current_merged)
                current_merged = next_stroke
        
        merged_strokes.append(current_merged)
        return merged_strokes