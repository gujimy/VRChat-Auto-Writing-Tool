"""构建脚本 - 使用PyInstaller打包为exe。"""

import os
import sys
import shutil
import subprocess


def main():
    print("=" * 50)
    print("VRChat文字绘图工具 - 构建脚本")
    print("=" * 50)
    print()
    
    # 检查PyInstaller
    print("[1/5] 检查依赖包...")
    try:
        import PyInstaller
        print("PyInstaller已安装")
    except ImportError:
        print("正在安装PyInstaller...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "pyinstaller"])
    
    # 清理旧文件
    print()
    print("[2/5] 清理旧的构建文件...")
    for dir_name in ['build', 'dist', '__pycache__', 'src/__pycache__']:
        if os.path.exists(dir_name):
            shutil.rmtree(dir_name)
            print(f"已删除: {dir_name}")
    
    # 构建参数
    print()
    print("[3/5] 开始构建exe文件...")
    
    pyinstaller_args = [
        sys.executable,
        "-m", "PyInstaller",
        "--noconfirm",
        "--name", "VRChatTextDrawer",
        "--windowed",
        "--onefile",
        "--add-data", "src;src",
        "--hidden-import", "PIL",
        "--hidden-import", "PIL.Image",
        "--hidden-import", "PIL.ImageDraw",
        "--hidden-import", "PIL.ImageFont",
        "--hidden-import", "cv2",
        "--hidden-import", "numpy",
        "--hidden-import", "skimage",
        "--hidden-import", "skimage.morphology",
        "--hidden-import", "keyboard",
        "--hidden-import", "win32gui",
        "--hidden-import", "win32con",
        "--collect-all", "cv2",
        "--collect-all", "PIL",
        "--collect-all", "skimage",
        "main.py"
    ]
    
    # 执行构建
    result = subprocess.run(pyinstaller_args)
    
    if result.returncode != 0:
        print()
        print("[错误] 构建失败!")
        return 1
    
    # 清理临时文件
    print()
    print("[4/5] 清理临时文件...")
    for dir_name in ['build', '__pycache__', 'src/__pycache__']:
        if os.path.exists(dir_name):
            shutil.rmtree(dir_name)
    
    spec_file = "VRChatTextDrawer.spec"
    if os.path.exists(spec_file):
        os.remove(spec_file)
    
    # 验证并重命名
    print()
    print("[5/5] 验证构建结果...")
    
    exe_path = os.path.join("dist", "VRChatTextDrawer.exe")
    if os.path.exists(exe_path):
        print()
        print("=" * 50)
        print("[成功] 构建完成!")
        print("=" * 50)
        print()
        
        # 尝试重命名为中文
        chinese_name = os.path.join("dist", "VRChat文字绘图工具.exe")
        try:
            os.rename(exe_path, chinese_name)
            print(f"可执行文件位置: {chinese_name}")
            print(f"文件大小: {os.path.getsize(chinese_name) / 1024 / 1024:.2f} MB")
        except Exception as e:
            print(f"可执行文件位置: {exe_path}")
            print(f"文件大小: {os.path.getsize(exe_path) / 1024 / 1024:.2f} MB")
            print(f"注意: 未能重命名为中文 ({e})")
        
        print()
        return 0
    else:
        print("[错误] 未找到生成的exe文件")
        return 1


if __name__ == "__main__":
    try:
        exit_code = main()
        print()
        input("按回车键退出...")
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n构建已取消")
        sys.exit(1)
    except Exception as e:
        print(f"\n发生错误: {e}")
        import traceback
        traceback.print_exc()
        input("按回车键退出...")
        sys.exit(1)