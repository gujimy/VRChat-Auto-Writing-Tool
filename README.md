# VRChat 文字绘图工具

一个用于在 VRChat 中自动绘制文字的 Python 工具。通过文字矢量化和智能笔画排序，实现自然流畅的手写效果。

## ✨ 核心特性

- 🎨 **智能矢量化** - 将文字转换为可绘制的笔画路径
- 🔄 **优化绘制顺序** - 分层TSP算法，从上到下、从左到右自然书写
- ⚡ **精确控制** - 相对鼠标移动配合误差累积，确保绘图精度
- 🎯 **参数可调** - 灵敏度、速度、字体大小等全面可配置
- 🖥️ **图形界面** - 直观的 GUI 操作，实时预览笔画效果

## 🚀 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
```

### 运行程序

```bash
python main.py
```

### 使用步骤

1. **输入文字** - 在文本框中输入要绘制的内容
2. **生成笔画** - 点击"生成笔画"按钮，预览绘制路径
3. **调整参数** - 根据需要调整字体、绘图参数
4. **开始绘制** - 按 `F9` 或点击"开始绘画"，3秒后自动绘制
5. **停止绘制** - 按 `F10` 或点击"停止绘画"

## 📁 项目结构

```
vrchat_text_drawer/
├── main.py              # 程序入口
├── src/
│   ├── __init__.py      # 包初始化
│   ├── config.py        # 配置管理
│   ├── data_types.py    # 数据结构
│   ├── vectorizer.py    # 文字矢量化
│   ├── drawer.py        # 绘图控制
│   ├── ui.py            # 图形界面
│   ├── win32_mouse.py   # 鼠标控制
│   └── logger.py        # 日志记录
├── requirements.txt     # 依赖列表
└── README.md           # 本文档
```

## 🎯 核心算法

### 绘制顺序优化

采用**高级分层TSP算法**（[`src/vectorizer.py`](src/vectorizer.py:568-808)）：

1. **分层处理** - 按Y坐标将笔画分为上、中、下3层
2. **层间顺序** - 从上到下依次绘制各层
3. **层内优化** - 从左到右贪心选择最优笔画

**评分系统**综合考虑：
- 距离成本（最小化提笔移动）
- X方向偏好（优先向右，惩罚系数0.3）
- 方向一致性（流畅度权重5.0）
- 智能连接（自动选择正向/反向）

### 精确绘图控制

- **相对移动** - 使用 Win32 API 的相对鼠标移动
- **误差累积** - 累积浮点误差，确保长距离精度
- **分步移动** - 提笔状态下根据速度分步移动

## ⚙️ 参数说明

### 字体设置
- **字体大小** - 控制文字渲染尺寸（10-300px）
- **最小笔画长度** - 过滤短笔画（1-20点）
- **去除分叉力度** - 修剪骨架毛刺（0-20）
- **笔画连接力度** - 膨胀连接断裂（0-10）

### 绘图参数
- **绘画灵敏度** - 鼠标移动倍数（0.1-5.0）
- **点间延迟** - 绘制速度控制（0.001-0.2s）
- **提笔速度** - 提笔移动速度（0-100%）
- **画布大小** - VRChat画布尺寸（100-2000px）

## 🔧 API 使用

```python
from src.vectorizer import TextVectorizer
from src.drawer import VRChatDrawer
from src.config import DrawingConfig

# 创建矢量化器
vectorizer = TextVectorizer()
vectorizer.font_size = 120

# 生成笔画
strokes = vectorizer.process_text("你好")

# 创建绘图器（自定义配置）
config = DrawingConfig(
    sensitivity=1.5,
    point_delay=0.02,
    lift_pen_speed=80.0
)
drawer = VRChatDrawer(config)

# 设置笔画并绘制
drawer.set_strokes(strokes, vectorizer.image_width, vectorizer.image_height)
drawer.start_drawing()
```

## 📋 依赖项

- **Python 3.7+**
- **opencv-python** - 图像处理
- **numpy** - 数值计算
- **Pillow** - 图像渲染
- **scikit-image** - 骨架化算法
- **pywin32** - Windows API
- **keyboard** - 全局热键

详见 [`requirements.txt`](requirements.txt)

## 🎨 代码特点

本项目遵循 Python 最佳实践：

- ✅ **PEP 8** 代码风格规范
- ✅ **类型提示** 完整的类型标注
- ✅ **文档字符串** Google 风格文档
- ✅ **模块化设计** 单一职责原则
- ✅ **配置分离** 集中式配置管理
- ✅ **错误处理** 完善的异常处理
- ✅ **线程安全** 绘图过程线程安全

## 📝 版本

当前版本: **1.0.0**

## ⚠️ 注意事项

1. 仅支持 Windows 系统（使用 Win32 API）
2. 需要管理员权限以使用全局热键
3. 绘制前确保 VRChat 窗口标题为 "VRChat"
4. 建议在绘制前调整好 VRChat 画笔位置（对准画布中心）

## 🔗 相关链接

- 绘制顺序算法：[`src/vectorizer.py:568-808`](src/vectorizer.py:568-808)
- 绘图控制逻辑：[`src/drawer.py:297-460`](src/drawer.py:297-460)
- 配置参数定义：[`src/config.py`](src/config.py)