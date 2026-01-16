"""VRChat文字绘图工具 - 主程序入口。"""

import tkinter as tk
import sys
import os

# 确保能够导入src目录中的模块
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.ui import TextDrawerGUI


def main():
    """主函数:创建并运行GUI应用。"""
    try:
        root = tk.Tk()
        app = TextDrawerGUI(root)
        root.mainloop()
    except KeyboardInterrupt:
        print("\n程序被用户中断")
        sys.exit(0)
    except Exception as e:
        print(f"程序运行出错: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()