#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
模型下载进度窗口
"""

import tkinter as tk
from tkinter import ttk
import threading


class DownloadProgressWindow:
    """模型下载进度窗口"""
    
    def __init__(self):
        """初始化进度窗口"""
        self.root = tk.Tk()
        self.root.title("模型下载中...")
        self.root.geometry("500x200")
        self.root.resizable(False, False)
        
        # 居中显示
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')
        
        # 设置窗口置顶
        self.root.attributes('-topmost', True)
        
        # 创建界面
        self._create_widgets()
        
        self.is_closed = False
    
    def _create_widgets(self):
        """创建界面组件"""
        # 标题
        title_label = tk.Label(self.root, text="首次运行 - 正在下载AI模型",
                               font=('Arial', 14, 'bold'))
        title_label.pack(pady=20)
        
        # 说明文字
        info_label = tk.Label(self.root, text="模型文件约90MB，请耐心等待...",
                              font=('Arial', 10))
        info_label.pack(pady=5)
        
        # 进度条
        self.progress = ttk.Progressbar(self.root, length=400, mode='indeterminate')
        self.progress.pack(pady=20)
        self.progress.start(10)
        
        # 状态文字
        self.status_label = tk.Label(self.root, text="正在下载模型文件...",
                                      font=('Arial', 9), fg='gray')
        self.status_label.pack(pady=5)
    
    def update_status(self, text):
        """更新状态文字"""
        if not self.is_closed:
            self.status_label.config(text=text)
            self.root.update()
    
    def close(self):
        """关闭窗口"""
        if not self.is_closed:
            self.is_closed = True
            self.progress.stop()
            self.root.destroy()
    
    def show(self):
        """显示窗口（非阻塞）"""
        # 在单独的线程中运行，避免阻塞主程序
        def run():
            try:
                self.root.mainloop()
            except:
                pass
        
        thread = threading.Thread(target=run, daemon=True)
        thread.start()


def show_download_progress():
    """显示下载进度窗口"""
    window = DownloadProgressWindow()
    window.show()
    return window


if __name__ == "__main__":
    # 测试
    import time
    window = show_download_progress()
    time.sleep(3)
    window.update_status("下载中... 50%")
    time.sleep(3)
    window.update_status("下载完成！")
    time.sleep(1)
    window.close()
