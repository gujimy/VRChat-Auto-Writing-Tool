"""数据类型定义模块 - 定义绘图相关的核心数据结构。"""

from dataclasses import dataclass, field
from typing import List, Tuple
from math import hypot, atan2


@dataclass
class DrawingPoint:
    """
    绘图点。
    
    表示二维平面上的一个坐标点,用于构成绘图路径。
    
    Attributes:
        x: X轴坐标(像素)
        y: Y轴坐标(像素)
    """
    x: float
    y: float

    def __repr__(self) -> str:
        """返回点的字符串表示。"""
        return f"DrawingPoint(x={self.x:.2f}, y={self.y:.2f})"


@dataclass
class DrawingStroke:
    """
    绘图笔画。
    
    表示一条连续的绘图路径,由多个点组成。
    笔画在绘制时会先将画笔移动到起点,然后按顺序连接所有点。
    
    Attributes:
        points: 组成笔画的点列表,按绘制顺序排列
    """
    points: List[DrawingPoint] = field(default_factory=list)

    def __repr__(self) -> str:
        """返回笔画的字符串表示。"""
        return f"DrawingStroke({len(self.points)} points)"

    def __len__(self) -> int:
        """返回笔画包含的点数。"""
        return len(self.points)

    @property
    def is_empty(self) -> bool:
        """检查笔画是否为空(没有点)。"""
        return len(self.points) == 0

    @property
    def start_point(self) -> DrawingPoint:
        """
        获取笔画的起点。
        
        Returns:
            起点坐标
            
        Raises:
            IndexError: 如果笔画为空
        """
        if self.is_empty:
            raise IndexError("Cannot get start point of empty stroke")
        return self.points[0]

    @property
    def end_point(self) -> DrawingPoint:
        """
        获取笔画的终点。
        
        Returns:
            终点坐标
            
        Raises:
            IndexError: 如果笔画为空
        """
        if self.is_empty:
            raise IndexError("Cannot get end point of empty stroke")
        return self.points[-1]
    
    @property
    def length(self) -> float:
        """
        计算笔画的总长度(欧氏距离累加)。
        
        Returns:
            笔画总长度
        """
        if len(self.points) < 2:
            return 0.0
        
        total_length = 0.0
        for i in range(len(self.points) - 1):
            p1, p2 = self.points[i], self.points[i + 1]
            total_length += hypot(p2.x - p1.x, p2.y - p1.y)
        return total_length
    
    @property
    def direction_vector(self) -> Tuple[float, float]:
        """
        计算笔画的整体方向向量(从起点到终点的单位向量)。
        
        Returns:
            (dx, dy) 标准化方向向量
        """
        if self.is_empty or len(self.points) < 2:
            return (0.0, 0.0)
        
        start, end = self.points[0], self.points[-1]
        dx = end.x - start.x
        dy = end.y - start.y
        length = hypot(dx, dy)
        
        if length < 1e-6:
            return (0.0, 0.0)
        
        return (dx / length, dy / length)
    
    @property
    def average_y(self) -> float:
        """
        计算笔画的平均Y坐标(用于分层排序)。
        
        Returns:
            平均Y坐标
        """
        if self.is_empty:
            return 0.0
        return sum(p.y for p in self.points) / len(self.points)
    
    @property
    def average_x(self) -> float:
        """
        计算笔画的平均X坐标。
        
        Returns:
            平均X坐标
        """
        if self.is_empty:
            return 0.0
        return sum(p.x for p in self.points) / len(self.points)
    
    def direction_consistency_with(self, other: 'DrawingStroke') -> float:
        """
        计算与另一笔画的方向一致性(点积)。
        
        Args:
            other: 另一笔画
            
        Returns:
            方向一致性得分 [-1, 1],值越大表示方向越一致
        """
        v1 = self.direction_vector
        v2 = other.direction_vector
        return v1[0] * v2[0] + v1[1] * v2[1]