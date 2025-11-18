#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
打包脚本

"""

import os
import subprocess
import sys

def build_exe():
    """打包为 exe"""
    print("=" * 60)
    print("NSFW Content Engagement Tracker - 打包工具")
    print("=" * 60)
    print()
    
    # 检查 PyInstaller
    try:
        import PyInstaller
        print("✓ PyInstaller 已安装")
    except ImportError:
        print("✗ PyInstaller 未安装")
        print("正在安装 PyInstaller...")
        subprocess.run([sys.executable, "-m", "pip", "install", "pyinstaller"])
    
    print()
    print("开始打包...")
    print()
    
    # 检查图标文件
    if not os.path.exists('icon.ico') and not os.path.exists('icon.png'):
        print("未找到图标文件，正在创建...")
        try:
            import create_icon
            create_icon.create_icon()
        except:
            print("创建图标失败，将使用默认图标")
    
    # 打包命令（多文件模式）
    cmd = [
        "pyinstaller",
        "--windowed",
        "--name=NSFW-Content-Engagement-Tracker",
        "--icon=icon.ico",
        "--add-data=icon.ico;.",
        "--hidden-import=PIL",
        "--hidden-import=pystray",
        "--hidden-import=tensorflow",
        "--hidden-import=nsfwpy",
        "--hidden-import=reportlab",
        "--hidden-import=nsfw_db",
        "--hidden-import=gui_app",
        "--hidden-import=pdf_exporter",
        "--hidden-import=config_manager",
        "--hidden-import=download_progress",
        "main.py"
    ]
    
    try:
        result = subprocess.run(cmd, check=True)
        
        print()
        print("=" * 60)
        print("✓ 打包成功！")
        print("=" * 60)
        print()
        print("可执行文件位于: dist\\NSFW-Content-Engagement-Tracker\\NSFW-Content-Engagement-Tracker.exe")
        print()
        print("注意事项：")
        print("  1. 首次运行会自动下载模型文件（约90MB）")
        print("  2. 数据库文件会自动创建")
        print("  3. 文件较大是正常的（包含深度学习框架）")
        print()
        
    except subprocess.CalledProcessError as e:
        print()
        print("=" * 60)
        print("✗ 打包失败")
        print("=" * 60)
        print(f"错误: {e}")
        print()
        print("请检查:")
        print("  1. 是否安装了所有依赖")
        print("  2. 是否有足够的磁盘空间")
        print("  3. 查看详细错误信息")
        return 1
    
    return 0

if __name__ == "__main__":
    try:
        exit_code = build_exe()
        input("\n按回车键退出...")
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n\n用户中断")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n发生错误: {e}")
        import traceback
        traceback.print_exc()
        input("\n按回车键退出...")
        sys.exit(1)
