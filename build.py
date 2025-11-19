#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
打包脚本
解决 dataclasses 版本报错问题
"""

import os
import subprocess
import sys
import shutil
import stat
import re


def remove_readonly(func, path, _):
    """强制清除只读属性"""
    try:
        os.chmod(path, stat.S_IWRITE)
        func(path)
    except Exception as e:
        pass


def check_and_upgrade_pyinstaller():
    """检查并自动升级 PyInstaller"""
    print("正在检查 PyInstaller 版本...")
    try:
        # 以此命令获取版本信息
        result = subprocess.run(
            [sys.executable, "-m", "PyInstaller", "--version"],
            capture_output=True, text=True
        )
        version = result.stdout.strip()
        print(f"当前版本: {version}")

        # 简单的版本检查，如果不是 6 开头，或者报错，就强制升级
        # 你的日志显示是 5.13.2，这会导致 Python 3.11 下的 dataclasses 报错
        if not version.startswith("6."):
            print("⚠️ 检测到旧版本 PyInstaller，正在自动升级以适配 Python 3.11...")
            print("执行: pip install --upgrade pyinstaller pyinstaller-hooks-contrib")

            subprocess.check_call([
                sys.executable, "-m", "pip", "install",
                "--upgrade", "pyinstaller", "pyinstaller-hooks-contrib"
            ])
            print("✓ 升级完成！")
        else:
            print("✓ PyInstaller 版本符合要求")

    except Exception as e:
        print(f"版本检查异常: {e}，尝试强制升级...")
        try:
            subprocess.check_call([
                sys.executable, "-m", "pip", "install",
                "--upgrade", "pyinstaller", "pyinstaller-hooks-contrib"
            ])
        except:
            pass


def clean_previous_build():
    """清理构建文件夹"""
    print("正在清理旧文件...")
    dirs = ['build', 'dist', '__pycache__']
    for d in dirs:
        if os.path.exists(d):
            try:
                shutil.rmtree(d, onerror=remove_readonly)
            except Exception as e:
                print(f"  ! 删除 {d} 失败: {e}")
                print("  ! 请手动删除该文件夹后重试")
                return False

    for f in os.listdir('.'):
        if f.endswith('.spec'):
            try:
                os.remove(f)
            except:
                pass
    return True


def build_exe():
    print("=" * 60)
    print("NSFW Monitor - 自动修复打包工具 V4")
    print("=" * 60)

    # 1. 自动升级环境
    check_and_upgrade_pyinstaller()
    print("-" * 60)

    # 2. 清理
    if not clean_previous_build():
        return 1

    # 3. 构造命令
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm",
        "--onedir",
        "--windowed",
        "--clean",

        # 基础
        "--name=NSFW-Monitor",
        "--icon=icon.ico",
        "--add-data=icon.ico;.",

        # 隐藏导入
        "--hidden-import=PIL",
        "--hidden-import=pystray",
        "--hidden-import=reportlab",
        "--hidden-import=sqlite3",
        "--hidden-import=tkinter",
        "--hidden-import=nsfw_db",
        "--hidden-import=config_manager",
        "--hidden-import=download_progress",
        "--hidden-import=gui_app",
        "--hidden-import=pdf_exporter",
        "--hidden-import=abstinence_tracker",

        # AI 库
        "--hidden-import=transformers",
        "--hidden-import=torch",
        "--hidden-import=numpy",
        "--hidden-import=packaging",
        "--hidden-import=filelock",
        "--hidden-import=requests",
        "--hidden-import=tqdm",
        "--hidden-import=regex",
        "--hidden-import=tokenizers",

        # 元数据 (关键)
        "--copy-metadata=transformers",
        "--copy-metadata=torch",
        "--copy-metadata=tqdm",
        "--copy-metadata=regex",
        "--copy-metadata=requests",
        "--copy-metadata=packaging",
        "--copy-metadata=filelock",
        "--copy-metadata=numpy",
        "--copy-metadata=tokenizers",

        # 排除
        "--exclude-module=tensorflow",
        "--exclude-module=matplotlib",
        "--exclude-module=ipython",
        "--exclude-module=pytest",

        "main.py"
    ]

    print("开始执行打包命令...")

    try:
        process = subprocess.Popen(
            cmd,
            stdout=sys.stdout,
            stderr=sys.stderr,
            universal_newlines=True
        )

        return_code = process.wait()

        print("-" * 60)
        if return_code == 0:
            print("✓ 打包成功！")
            exe_path = os.path.abspath("dist/NSFW-Monitor/NSFW-Monitor.exe")
            print(f"文件位置: {exe_path}")
            try:
                os.startfile(os.path.dirname(exe_path))
            except:
                pass
            return 0
        else:
            print(f"✗ 打包失败 (错误码: {return_code})")
            return 1

    except Exception as e:
        print(f"\n发生严重错误: {e}")
        return 1


if __name__ == "__main__":
    try:
        if not os.path.exists('icon.ico'):
            print("警告: 未找到 icon.ico")

        exit_code = build_exe()
        input("\n按回车键退出...")
        sys.exit(exit_code)
    except KeyboardInterrupt:
        sys.exit(1)