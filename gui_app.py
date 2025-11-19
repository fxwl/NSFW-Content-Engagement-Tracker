#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
NSFW 监控 GUI 界面

"""

import tkinter as tk
from tkinter import ttk, messagebox
import threading
import time
import os
from datetime import datetime
from nsfw_db import NSFWDatabase


class NSFWMonitorGUI:
    """NSFW 监控 GUI 主窗口"""

    def __init__(self, app_instance):
        """
        初始化 GUI

        Args:
            app_instance: NSFWMonitorApp 实例
        """
        self.app = app_instance
        self.db = NSFWDatabase()

        # 导入戒色追踪器
        from abstinence_tracker import AbstinenceTracker
        self.abstinence = AbstinenceTracker()

        # 创建主窗口
        self.root = tk.Tk()
        self.root.title("NSFW Content Engagement Tracker v1.1")

        # 获取屏幕尺寸并设置合适的窗口大小
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()

        # 根据屏幕大小设置窗口尺寸（平衡版）
        window_width = min(820, int(screen_width * 0.52))
        window_height = min(600, int(screen_height * 0.58))

        # 计算窗口居中位置
        x = (screen_width - window_width) // 2
        y = (screen_height - window_height) // 2

        self.root.geometry(f"{window_width}x{window_height}+{x}+{y}")
        self.root.resizable(True, True)

        # 设置窗口图标（使用现有的 icon.ico）
        try:
            icon_path = os.path.join(os.path.dirname(__file__), 'icon.ico')
            if os.path.exists(icon_path):
                self.root.iconbitmap(icon_path)
                print(f"已加载窗口图标: {icon_path}")
            else:
                print(f"图标文件不存在: {icon_path}")
        except Exception as e:
            print(f"设置窗口图标失败: {e}")

        # 设置窗口样式
        self.root.configure(bg='#f8f9fa')

        # 设置窗口最小尺寸（平衡版）
        min_width = min(620, int(screen_width * 0.38))
        min_height = min(480, int(screen_height * 0.38))
        self.root.minsize(min_width, min_height)

        # 记录上次更新的记录数量，用于判断是否有新数据
        self.last_record_count = 0

        # 托盘图标
        self.tray_icon = None

        # 状态变量
        self.current_status = "safe"  # safe 或 danger
        self.last_nsfw_score = 0.0
        self.last_safe_score = 0.0

        # 创建界面
        self._create_widgets()

        # 启动更新线程
        self.running = True
        self.update_thread = threading.Thread(target=self._update_loop, daemon=True)
        self.update_thread.start()

        # 窗口关闭事件（根据配置决定行为）
        self.root.protocol("WM_DELETE_WINDOW", self._on_window_close)

        # 创建系统托盘图标
        self._create_tray_icon()

        # 自动启动监控
        if self.app.config.manager.get('auto_start_monitoring', True):
            self.root.after(1000, self._start_monitoring)  # 延迟1秒后自动启动

        # 启动时最小化
        if self.app.config.manager.get('minimize_to_tray', True):
            self.root.withdraw()  # 直接隐藏窗口，不显示
        else:
            self.root.deiconify()  # 显示窗口

    def _create_widgets(self):
        """创建界面组件 - 卡片风格"""
        # 设置主背景色
        self.root.configure(bg='#F0F2F5')

        # 顶部大保护盾状态区域
        self._create_hero_status_panel()

        # 戒色模式卡片
        self._create_abstinence_card()

        # 功能卡片区域（快速扫描、统计等）
        self._create_feature_cards()

        # 底部控制区域
        self._create_control_panel()

        # 记录列表区域
        self._create_records_panel()

    def _create_hero_status_panel(self):
        """创建状态面板 - 平衡版"""
        hero_frame = tk.Frame(self.root, bg='#FFFFFF', relief=tk.GROOVE, borderwidth=2)
        hero_frame.pack(fill=tk.X, padx=15, pady=(10, 5))

        # 左侧：圆形状态指示器（适中）
        shield_frame = tk.Frame(hero_frame, bg='#FFFFFF')
        shield_frame.pack(side=tk.LEFT, padx=10, pady=8)

        self.status_canvas = tk.Canvas(shield_frame, width=75, height=75, bg='#FFFFFF', highlightthickness=0)
        self.status_canvas.pack()

        # 绘制绿色圆形
        self.status_circle = self.status_canvas.create_oval(5, 5, 70, 70, fill='#4CAF50', outline='#2E7D32', width=2)

        # 绘制图标和文字（保存引用以便更新）
        self.status_icon = self.status_canvas.create_text(37, 30, text="😊", font=('Arial', 19), fill='white')
        self.status_text = self.status_canvas.create_text(37, 52, text="健康", font=('微软雅黑', 10, 'bold'),
                                                          fill='white')

        # 中间：状态信息
        info_frame = tk.Frame(hero_frame, bg='#FFFFFF')
        info_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=8)

        # 大标题（适中）
        tk.Label(info_frame, text="NSFW Content Engagement",
                 font=('微软雅黑', 11, 'bold'), fg='#D81B60', bg='#FFFFFF').pack(anchor=tk.W, pady=(0, 4))

        # 监控状态
        status_row = tk.Frame(info_frame, bg='#FFFFFF')
        status_row.pack(anchor=tk.W, pady=1)
        tk.Label(status_row, text="监控状态:", font=('微软雅黑', 9),
                 fg='#616161', bg='#FFFFFF').pack(side=tk.LEFT)
        self.monitor_status_label = tk.Label(status_row, text="运行中",
                                             font=('微软雅黑', 9, 'bold'), fg='#4CAF50', bg='#FFFFFF')
        self.monitor_status_label.pack(side=tk.LEFT, padx=(6, 0))

        # 最后检测时间
        time_row = tk.Frame(info_frame, bg='#FFFFFF')
        time_row.pack(anchor=tk.W, pady=1)
        tk.Label(time_row, text="最后检测:", font=('微软雅黑', 9),
                 fg='#616161', bg='#FFFFFF').pack(side=tk.LEFT)
        self.last_check_label = tk.Label(time_row, text="22:05:39",
                                         font=('微软雅黑', 9), fg='#212121', bg='#FFFFFF')
        self.last_check_label.pack(side=tk.LEFT, padx=(6, 0))

        # 分数显示
        scores_row = tk.Frame(info_frame, bg='#FFFFFF')
        scores_row.pack(anchor=tk.W, pady=1)

        # 色图指数
        tk.Label(scores_row, text="色图:", font=('微软雅黑', 9),
                 fg='#616161', bg='#FFFFFF').pack(side=tk.LEFT)
        self.nsfw_score_label = tk.Label(scores_row, text="0.0010 (0.1%)",
                                         font=('微软雅黑', 9, 'bold'), fg='#D32F2F', bg='#FFFFFF')
        self.nsfw_score_label.pack(side=tk.LEFT, padx=(6, 12))

        # 健康指数
        tk.Label(scores_row, text="健康:", font=('微软雅黑', 9),
                 fg='#616161', bg='#FFFFFF').pack(side=tk.LEFT)
        self.safe_score_label = tk.Label(scores_row, text="0.9990 (99.9%)",
                                         font=('微软雅黑', 9, 'bold'), fg='#388E3C', bg='#FFFFFF')
        self.safe_score_label.pack(side=tk.LEFT, padx=(6, 0))

        # 右侧：详细信息按钮（适中）
        btn_frame = tk.Frame(hero_frame, bg='#FFFFFF')
        btn_frame.pack(side=tk.RIGHT, padx=10, pady=8)

        detail_btn = tk.Button(btn_frame, text="详细",
                               font=('微软雅黑', 9, 'bold'), bg='#00ACC1', fg='white',
                               activebackground='#0097A7', activeforeground='white',
                               relief=tk.FLAT, padx=14, pady=7, cursor='hand2',
                               command=self._show_detection_records_window)
        detail_btn.pack()

    def _create_abstinence_card(self):
        """创建戒色模式卡片 - 平衡版"""
        abs_card = tk.Frame(self.root, bg='#FFFFFF', relief=tk.GROOVE, borderwidth=2)
        abs_card.pack(fill=tk.X, padx=15, pady=(5, 5))

        # 内容区域
        content_frame = tk.Frame(abs_card, bg='#FFFFFF')
        content_frame.pack(fill=tk.X, padx=15, pady=8)

        # 左侧：戒色天数（适中）
        left_frame = tk.Frame(content_frame, bg='#FFFFFF')
        left_frame.pack(side=tk.LEFT, padx=(0, 15))

        tk.Label(left_frame, text="戒色天数", font=('微软雅黑', 10, 'bold'),
                 fg='#FF6F00', bg='#FFFFFF').pack(anchor=tk.W)

        days_frame = tk.Frame(left_frame, bg='#FFFFFF')
        days_frame.pack(pady=3)

        self.abstinence_days_label = tk.Label(days_frame, text="--",
                                              font=('Arial', 28, 'bold'),
                                              fg='#FF6F00', bg='#FFFFFF')
        self.abstinence_days_label.pack(side=tk.LEFT)

        tk.Label(days_frame, text=" 天", font=('微软雅黑', 14),
                 fg='#FF6F00', bg='#FFFFFF').pack(side=tk.LEFT, padx=(2, 0))

        self.abstinence_start_label = tk.Label(left_frame, text="未开始",
                                               font=('微软雅黑', 8),
                                               fg='#757575', bg='#FFFFFF')
        self.abstinence_start_label.pack(anchor=tk.W, pady=(2, 0))

        # 中间：统计数据（自适应铺满）
        stats_frame = tk.Frame(content_frame, bg='#FFFFFF')
        stats_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=8)

        # 三个统计卡片横向排列，自适应宽度
        stats_row = tk.Frame(stats_frame, bg='#FFFFFF')
        stats_row.pack(fill=tk.BOTH, expand=True)

        # 配置列权重和行权重，使其均匀分布并铺满
        for i in range(3):
            stats_row.columnconfigure(i, weight=1)
        stats_row.grid_rowconfigure(0, weight=1)

        # 色图检测
        card1 = self._create_stat_mini_card_grid(stats_row, "🔞 色图检测", "0", "次",
                                                 self, 'period_nsfw_label', '#FFEBEE', '#D32F2F')
        card1.grid(row=0, column=0, padx=4, pady=0, sticky='nsew')

        # 历史最佳
        card2 = self._create_stat_mini_card_grid(stats_row, "🥇 历史最佳", "0", "天",
                                                 self, 'best_record_label', '#E8F5E9', '#388E3C')
        card2.grid(row=0, column=1, padx=4, pady=0, sticky='nsew')

        # 平均坚持
        card3 = self._create_stat_mini_card_grid(stats_row, "📊 平均坚持", "0", "天",
                                                 self, 'avg_days_label', '#E3F2FD', '#1976D2')
        card3.grid(row=0, column=2, padx=4, pady=0, sticky='nsew')

        # 右侧：按钮（适中）
        btn_frame = tk.Frame(content_frame, bg='#FFFFFF')
        btn_frame.pack(side=tk.RIGHT, padx=(10, 0))

        # 初始显示"开始戒色"按钮（绿色）
        self.relapse_button = tk.Button(btn_frame, text="开始戒色",
                                        font=('微软雅黑', 10, 'bold'),
                                        bg='#388E3C', fg='white',
                                        activebackground='#2E7D32',
                                        activeforeground='white',
                                        relief=tk.FLAT,
                                        width=9,
                                        cursor='hand2',
                                        command=self._on_relapse_click)
        self.relapse_button.pack(pady=2)

        tk.Button(btn_frame, text="查看历史",
                  font=('微软雅黑', 8),
                  bg='#757575', fg='white',
                  activebackground='#616161',
                  activeforeground='white',
                  relief=tk.FLAT,
                  width=9,
                  cursor='hand2',
                  command=self._show_abstinence_history).pack(pady=2)

    def _create_stat_mini_card(self, parent, title, value, unit, obj, label_name, bg_color, fg_color):
        """创建小统计卡片（旧版）"""
        card = tk.Frame(parent, bg=bg_color, relief=tk.FLAT, borderwidth=0)
        card.pack_propagate(False)
        card.config(width=140, height=90)

        tk.Label(card, text=title, font=('微软雅黑', 9),
                 fg='#616161', bg=bg_color).pack(pady=(10, 5))

        value_frame = tk.Frame(card, bg=bg_color)
        value_frame.pack()

        label = tk.Label(value_frame, text=value,
                         font=('Arial', 24, 'bold'),
                         fg=fg_color, bg=bg_color)
        label.pack(side=tk.LEFT)
        setattr(obj, label_name, label)

        tk.Label(value_frame, text=f" {unit}", font=('微软雅黑', 12),
                 fg=fg_color, bg=bg_color).pack(side=tk.LEFT)

        return card

    def _create_stat_mini_card_grid(self, parent, title, value, unit, obj, label_name, bg_color, fg_color):
        """创建小统计卡片（自适应铺满，居中显示）"""
        card = tk.Frame(parent, bg=bg_color, relief=tk.RAISED, borderwidth=1)
        
        # 让卡片内容垂直和水平居中
        card.grid_rowconfigure(0, weight=1)
        card.grid_columnconfigure(0, weight=1)
        
        # 内容容器（居中）
        content = tk.Frame(card, bg=bg_color)
        content.grid(row=0, column=0)

        tk.Label(content, text=title, font=('微软雅黑', 10),
                 fg='#616161', bg=bg_color).pack(pady=(8, 5))

        value_frame = tk.Frame(content, bg=bg_color)
        value_frame.pack()

        label = tk.Label(value_frame, text=value,
                         font=('Arial', 24, 'bold'),
                         fg=fg_color, bg=bg_color)
        label.pack(side=tk.LEFT)
        setattr(obj, label_name, label)

        tk.Label(value_frame, text=f" {unit}", font=('微软雅黑', 13),
                 fg=fg_color, bg=bg_color).pack(side=tk.LEFT, padx=(2, 0))
        
        # 底部留白
        tk.Label(content, text="", bg=bg_color).pack(pady=(0, 8))

        return card

    def _create_feature_cards(self):
        """创建功能卡片区域（自适应铺满）"""
        cards_container = tk.Frame(self.root, bg='#F0F2F5')
        cards_container.pack(fill=tk.BOTH, expand=True, padx=15, pady=(5, 10))

        # 配置列权重，让两个卡片均匀分布
        cards_container.grid_columnconfigure(0, weight=1)
        cards_container.grid_columnconfigure(1, weight=1)
        cards_container.grid_rowconfigure(0, weight=1)

        # 今日统计数据卡片
        today_card = tk.Frame(cards_container, bg='#FFFFFF', relief=tk.GROOVE, borderwidth=2, cursor='hand2')
        today_card.grid(row=0, column=0, padx=(0, 5), sticky='nsew')

        # 绑定点击事件到卡片和所有子组件
        def goto_daily_analysis(e=None):
            self._show_daily_analysis()

        today_card.bind('<Button-1>', goto_daily_analysis)

        today_content = tk.Frame(today_card, bg='#FFFFFF', cursor='hand2')
        today_content.pack(fill=tk.BOTH, expand=True, padx=20, pady=15)
        today_content.bind('<Button-1>', goto_daily_analysis)

        icon_label = tk.Label(today_content, text="📅", font=('Arial', 32), bg='#FFFFFF', cursor='hand2')
        icon_label.pack(pady=(10, 8))
        icon_label.bind('<Button-1>', goto_daily_analysis)

        title_label = tk.Label(today_content, text="今日统计数据", font=('微软雅黑', 13, 'bold'),
                               fg='#212121', bg='#FFFFFF', cursor='hand2')
        title_label.pack()
        title_label.bind('<Button-1>', goto_daily_analysis)

        # 今日统计数字（自适应）
        today_stats_row = tk.Frame(today_content, bg='#FFFFFF', cursor='hand2')
        today_stats_row.pack(fill=tk.BOTH, expand=True, pady=(15, 10))
        today_stats_row.bind('<Button-1>', goto_daily_analysis)

        self.stat_labels = {}
        today_stat_items = [
            ("总计", "today", "#1976D2"),
            ("色图", "today_nsfw", "#D32F2F"),
            ("健康", "today_safe", "#388E3C")
        ]

        for text, key, color in today_stat_items:
            item_frame = tk.Frame(today_stats_row, bg='#FFFFFF', cursor='hand2')
            item_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=8)
            item_frame.bind('<Button-1>', goto_daily_analysis)

            text_label = tk.Label(item_frame, text=text, font=('微软雅黑', 10),
                                  fg='#757575', bg='#FFFFFF', cursor='hand2')
            text_label.pack(pady=(0, 5))
            text_label.bind('<Button-1>', goto_daily_analysis)

            label = tk.Label(item_frame, text="0", font=('Arial', 24, 'bold'),
                             fg=color, bg='#FFFFFF', cursor='hand2')
            label.pack()
            label.bind('<Button-1>', goto_daily_analysis)
            self.stat_labels[key] = label

        # 查看统计数据卡片
        stats_card = tk.Frame(cards_container, bg='#FFFFFF', relief=tk.GROOVE, borderwidth=2, cursor='hand2')
        stats_card.grid(row=0, column=1, padx=(5, 0), sticky='nsew')

        # 绑定点击事件到卡片和所有子组件
        def goto_statistics(e=None):
            self._show_statistics()

        stats_card.bind('<Button-1>', goto_statistics)

        stats_content = tk.Frame(stats_card, bg='#FFFFFF', cursor='hand2')
        stats_content.pack(fill=tk.BOTH, expand=True, padx=20, pady=15)
        stats_content.bind('<Button-1>', goto_statistics)

        icon_label2 = tk.Label(stats_content, text="📊", font=('Arial', 32), bg='#FFFFFF', cursor='hand2')
        icon_label2.pack(pady=(10, 8))
        icon_label2.bind('<Button-1>', goto_statistics)

        title_label2 = tk.Label(stats_content, text="查看统计数据", font=('微软雅黑', 13, 'bold'),
                                fg='#212121', bg='#FFFFFF', cursor='hand2')
        title_label2.pack()
        title_label2.bind('<Button-1>', goto_statistics)

        # 统计数字（自适应）
        stats_row = tk.Frame(stats_content, bg='#FFFFFF', cursor='hand2')
        stats_row.pack(fill=tk.BOTH, expand=True, pady=(15, 10))
        stats_row.bind('<Button-1>', goto_statistics)

        stat_items = [
            ("总计", "total", "#1976D2"),
            ("色图", "danger", "#D32F2F"),
            ("健康", "safe", "#388E3C")
        ]

        for text, key, color in stat_items:
            item_frame = tk.Frame(stats_row, bg='#FFFFFF', cursor='hand2')
            item_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=8)
            item_frame.bind('<Button-1>', goto_statistics)

            text_label2 = tk.Label(item_frame, text=text, font=('微软雅黑', 10),
                                   fg='#757575', bg='#FFFFFF', cursor='hand2')
            text_label2.pack(pady=(0, 5))
            text_label2.bind('<Button-1>', goto_statistics)

            label = tk.Label(item_frame, text="0", font=('Arial', 24, 'bold'),
                             fg=color, bg='#FFFFFF', cursor='hand2')
            label.pack()
            label.bind('<Button-1>', goto_statistics)
            self.stat_labels[key] = label

    def _create_abstinence_panel(self):
        """创建戒色模式面板（紧凑版）"""
        abs_frame = tk.Frame(self.root, relief=tk.GROOVE, borderwidth=2, bg='#FFF3E0')
        abs_frame.pack(fill=tk.X, padx=15, pady=5)

        # 左侧：戒色天数显示（紧凑）
        left_frame = tk.Frame(abs_frame, bg='#FFF3E0')
        left_frame.pack(side=tk.LEFT, padx=15, pady=10)

        tk.Label(left_frame, text="🏆 戒色", font=('微软雅黑', 12, 'bold'),
                 bg='#FFF3E0', fg='#E65100').pack(anchor=tk.W)

        # 戒色天数（缩小字体）
        days_display_frame = tk.Frame(left_frame, bg='#FFF3E0')
        days_display_frame.pack(pady=5)

        self.abstinence_days_label = tk.Label(days_display_frame, text="0",
                                              font=('Arial', 32, 'bold'),
                                              bg='#FFF3E0', fg='#FF6F00')
        self.abstinence_days_label.pack(side=tk.LEFT)

        tk.Label(days_display_frame, text=" 天", font=('微软雅黑', 16, 'bold'),
                 bg='#FFF3E0', fg='#FF6F00').pack(side=tk.LEFT)

        # 开始时间（显示时分）
        self.abstinence_start_label = tk.Label(left_frame, text="开始: --",
                                               font=('微软雅黑', 9),
                                               bg='#FFF3E0', fg='#5D4037')
        self.abstinence_start_label.pack(anchor=tk.W)

        # 中间：统计信息（横向排列，更紧凑）
        middle_frame = tk.Frame(abs_frame, bg='#FFF3E0')
        middle_frame.pack(side=tk.LEFT, padx=10, pady=10, fill=tk.BOTH, expand=True)

        # 统计信息横向排列
        stats_row = tk.Frame(middle_frame, bg='#FFF3E0')
        stats_row.pack(fill=tk.X)

        # 色图检测次数
        nsfw_frame = tk.Frame(stats_row, bg='#FFF3E0')
        nsfw_frame.pack(side=tk.LEFT, padx=10)
        tk.Label(nsfw_frame, text="🔞", font=('微软雅黑', 12),
                 bg='#FFF3E0').pack(side=tk.LEFT)
        self.period_nsfw_label = tk.Label(nsfw_frame, text="0",
                                          font=('微软雅黑', 14, 'bold'),
                                          bg='#FFF3E0', fg='#D32F2F')
        self.period_nsfw_label.pack(side=tk.LEFT, padx=2)
        tk.Label(nsfw_frame, text="次", font=('微软雅黑', 9),
                 bg='#FFF3E0', fg='#5D4037').pack(side=tk.LEFT)

        # 历史最佳
        best_frame = tk.Frame(stats_row, bg='#FFF3E0')
        best_frame.pack(side=tk.LEFT, padx=10)
        tk.Label(best_frame, text="🥇", font=('微软雅黑', 12),
                 bg='#FFF3E0').pack(side=tk.LEFT)
        self.best_record_label = tk.Label(best_frame, text="0",
                                          font=('微软雅黑', 14, 'bold'),
                                          bg='#FFF3E0', fg='#388E3C')
        self.best_record_label.pack(side=tk.LEFT, padx=2)
        tk.Label(best_frame, text="天", font=('微软雅黑', 9),
                 bg='#FFF3E0', fg='#5D4037').pack(side=tk.LEFT)

        # 平均坚持
        avg_frame = tk.Frame(stats_row, bg='#FFF3E0')
        avg_frame.pack(side=tk.LEFT, padx=10)
        tk.Label(avg_frame, text="📊", font=('微软雅黑', 12),
                 bg='#FFF3E0').pack(side=tk.LEFT)
        self.avg_days_label = tk.Label(avg_frame, text="0",
                                       font=('微软雅黑', 14, 'bold'),
                                       bg='#FFF3E0', fg='#1976D2')
        self.avg_days_label.pack(side=tk.LEFT, padx=2)
        tk.Label(avg_frame, text="天", font=('微软雅黑', 9),
                 bg='#FFF3E0', fg='#5D4037').pack(side=tk.LEFT)

        # 右侧：按钮（紧凑）
        right_frame = tk.Frame(abs_frame, bg='#FFF3E0')
        right_frame.pack(side=tk.RIGHT, padx=15, pady=10)

        # 开冲/开始按钮（根据状态动态显示）
        self.relapse_button = tk.Button(right_frame, text="💥 开冲",
                                        font=('微软雅黑', 11, 'bold'),
                                        bg='#D32F2F', fg='white',
                                        activebackground='#B71C1C',
                                        activeforeground='white',
                                        width=9, height=1,
                                        cursor='hand2',
                                        command=self._on_relapse_click)
        self.relapse_button.pack(side=tk.LEFT, padx=3)

        # 查看历史按钮
        history_button = tk.Button(right_frame, text="📜 历史",
                                   font=('微软雅黑', 9),
                                   bg='#757575', fg='white',
                                   activebackground='#616161',
                                   activeforeground='white',
                                   width=7, height=1,
                                   cursor='hand2',
                                   command=self._show_abstinence_history)
        history_button.pack(side=tk.LEFT, padx=3)

    def _create_statistics_panel(self):
        """创建统计信息面板"""
        stats_frame = tk.LabelFrame(self.root, text="统计信息", font=('Arial', 12, 'bold'), relief=tk.GROOVE,
                                    borderwidth=2)
        stats_frame.pack(fill=tk.X, padx=10, pady=5)

        # 创建统计卡片容器
        cards_frame = tk.Frame(stats_frame)
        cards_frame.pack(fill=tk.X, expand=False, padx=10, pady=10)

        # 配置列权重，使其均匀分布
        for i in range(4):
            cards_frame.columnconfigure(i, weight=1)

        # 总检测次数
        self._create_stat_card(cards_frame, "总观看次数", "0", "total", 0)

        # 色图检测次数
        self._create_stat_card(cards_frame, "色图次数", "0", "danger", 1)

        # 健康内容次数
        self._create_stat_card(cards_frame, "健康内容", "0", "safe", 2)

        # 今日检测
        self._create_stat_card(cards_frame, "今日观看", "0", "today", 3)

    def _create_stat_card(self, parent, title, value, key, column):
        """创建统计卡片"""
        # 高对比度颜色，确保可读性（WCAG AAA 标准）
        colors_map = {
            'total': {'bg': '#1976D2', 'fg': '#FFFFFF'},  # 深蓝 - 白字
            'danger': {'bg': '#D32F2F', 'fg': '#FFFFFF'},  # 深红 - 白字
            'safe': {'bg': '#388E3C', 'fg': '#FFFFFF'},  # 深绿 - 白字
            'today': {'bg': '#F57C00', 'fg': '#FFFFFF'}  # 深橙 - 白字
        }
        colors = colors_map.get(key, {'bg': '#757575', 'fg': '#FFFFFF'})

        card = tk.Frame(parent, relief=tk.RAISED, borderwidth=2, bg=colors['bg'])
        card.grid(row=0, column=column, padx=8, pady=8, sticky='nsew')
        parent.columnconfigure(column, weight=1)

        tk.Label(card, text=title, font=('微软雅黑', 10, 'bold'),
                 bg=colors['bg'], fg=colors['fg']).pack(pady=(15, 5))
        label = tk.Label(card, text=value, font=('Arial', 28, 'bold'),
                         bg=colors['bg'], fg=colors['fg'])
        label.pack(pady=(5, 15))

        # 保存标签引用
        if not hasattr(self, 'stat_labels'):
            self.stat_labels = {}
        self.stat_labels[key] = label

    def _create_control_panel(self):
        """创建控制面板 - 平衡版"""
        control_frame = tk.Frame(self.root, bg='#F0F2F5')
        control_frame.pack(fill=tk.X, padx=15, pady=(5, 8))

        # 居中按钮容器
        buttons_container = tk.Frame(control_frame, bg='#F0F2F5')
        buttons_container.pack()

        # 开始监控按钮
        self.start_button = tk.Button(buttons_container, text="开始监控", command=self._start_monitoring,
                                      bg='#757575', fg='white', font=('微软雅黑', 9, 'bold'),
                                      padx=18, pady=7, relief=tk.FLAT, cursor='hand2',
                                      activebackground='#616161')
        self.start_button.pack(side=tk.LEFT, padx=4)

        # 停止监控按钮
        self.stop_button = tk.Button(buttons_container, text="停止监控", command=self._stop_monitoring,
                                     bg='#F44336', fg='white', font=('微软雅黑', 9, 'bold'),
                                     padx=18, pady=7, relief=tk.FLAT, cursor='hand2',
                                     activebackground='#E53935')
        self.stop_button.pack(side=tk.LEFT, padx=4)

        # 最小化按钮
        tk.Button(buttons_container, text="最小化", command=self._minimize_to_tray,
                  bg='#9E9E9E', fg='white', font=('微软雅黑', 9, 'bold'),
                  padx=18, pady=7, relief=tk.FLAT, cursor='hand2',
                  activebackground='#757575').pack(side=tk.LEFT, padx=4)

        # 设置按钮
        tk.Button(buttons_container, text="设置", command=self._show_settings,
                  bg='#607D8B', fg='white', font=('微软雅黑', 9, 'bold'),
                  padx=18, pady=7, relief=tk.FLAT, cursor='hand2',
                  activebackground='#455A64').pack(side=tk.LEFT, padx=4)

    def _create_records_panel(self):
        """创建记录列表面板（已移至弹窗）"""
        self.records_tree = None

    def _create_records_panel_old(self):
        """旧版记录面板（已废弃）"""
        records_frame = tk.LabelFrame(self.root, text="最近检测记录",
                                      font=('微软雅黑', 11, 'bold'), relief=tk.GROOVE, borderwidth=2)
        records_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=10)

        # 顶部按钮栏
        button_frame = tk.Frame(records_frame)
        button_frame.pack(fill=tk.X, padx=5, pady=5)

        tk.Button(button_frame, text="🗑️ 清空记录", command=self._clear_records,
                  bg='#F44336', fg='white', font=('微软雅黑', 9, 'bold'),
                  padx=15, pady=5, cursor='hand2').pack(side=tk.RIGHT)

        # 创建表格 - 不固定高度，自适应
        columns = ('时间', '状态', '色图指数', '健康指数')
        self.records_tree = ttk.Treeview(records_frame, columns=columns, show='headings')

        # 设置列
        self.records_tree.heading('时间', text='检测时间')
        self.records_tree.heading('状态', text='状态')
        self.records_tree.heading('色图指数', text='色图指数')
        self.records_tree.heading('健康指数', text='健康指数')

        self.records_tree.column('时间', width=200)
        self.records_tree.column('状态', width=120, anchor=tk.CENTER)
        self.records_tree.column('色图指数', width=150, anchor=tk.CENTER)
        self.records_tree.column('健康指数', width=150, anchor=tk.CENTER)

        # 滚动条
        scrollbar = ttk.Scrollbar(records_frame, orient=tk.VERTICAL, command=self.records_tree.yview)
        self.records_tree.configure(yscrollcommand=scrollbar.set)

        self.records_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, pady=5)

        # 配置标签颜色 - 高对比度，确保可读性
        self.records_tree.tag_configure('danger', background='#FFEBEE', foreground='#C62828')
        self.records_tree.tag_configure('safe', background='#E8F5E9', foreground='#2E7D32')

    def _start_monitoring(self):
        """开始监控"""
        try:
            self.app.start_monitoring()
            # 更新按钮状态 - 开始按钮变灰凹陷，停止按钮变红凸起
            self.start_button.config(state=tk.DISABLED, relief=tk.SUNKEN, bg='#9E9E9E', borderwidth=1)
            self.stop_button.config(state=tk.NORMAL, relief=tk.RAISED, bg='#F44336', borderwidth=3)
            self.monitor_status_label.config(text="运行中", fg='#4CAF50')
            print("GUI: 监控已启动")
        except Exception as e:
            print(f"GUI: 启动监控失败: {e}")
            messagebox.showerror("错误", f"启动监控失败：{e}")

    def _stop_monitoring(self):
        """停止监控"""
        try:
            self.app.stop_monitoring()
            # 更新按钮状态 - 停止按钮变灰凹陷，开始按钮变绿凸起
            self.start_button.config(state=tk.NORMAL, relief=tk.RAISED, bg='#4CAF50', borderwidth=3)
            self.stop_button.config(state=tk.DISABLED, relief=tk.SUNKEN, bg='#9E9E9E', borderwidth=1)
            self.monitor_status_label.config(text="已停止", fg='#F44336')
            print("GUI: 监控已停止")
        except Exception as e:
            print(f"GUI: 停止监控失败: {e}")
            messagebox.showerror("错误", f"停止监控失败：{e}")

    def _clear_records(self):
        """清空记录列表"""
        if not self.records_tree:
            messagebox.showinfo("提示", "记录列表不可用")
            return

        if messagebox.askyesno("确认", "确定要清空所有显示的记录吗？\n（数据库中的记录不会被删除）"):
            for item in self.records_tree.get_children():
                self.records_tree.delete(item)
            self.last_record_count = 0
            messagebox.showinfo("完成", "记录列表已清空")

    def _show_statistics(self):
        """显示详细统计"""
        stats_window = tk.Toplevel(self.root)
        stats_window.title("详细统计")
        stats_window.geometry("750x650")
        stats_window.configure(bg='#F5F5F5')

        try:
            icon_path = os.path.join(os.path.dirname(__file__), 'icon.ico')
            if os.path.exists(icon_path):
                stats_window.iconbitmap(icon_path)
        except:
            pass

        stats = self.db.get_total_statistics()
        daily_stats = self.db.get_daily_statistics(30)

        # 标题
        title_frame = tk.Frame(stats_window, bg='#2196F3', height=50)
        title_frame.pack(fill=tk.X)
        title_frame.pack_propagate(False)
        tk.Label(title_frame, text="📊 详细统计", font=('微软雅黑', 15, 'bold'),
                 bg='#2196F3', fg='white').pack(pady=12)

        # 主容器（铺满）
        main_frame = tk.Frame(stats_window, bg='#F5F5F5')
        main_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=15)

        # 总体统计卡片
        overall_frame = tk.LabelFrame(main_frame, text="总体统计", font=('微软雅黑', 11, 'bold'),
                                      bg='#F5F5F5', relief=tk.GROOVE, borderwidth=2)
        overall_frame.pack(fill=tk.X, pady=(0, 10))

        # 统计卡片网格（自适应）
        cards_frame = tk.Frame(overall_frame, bg='#F5F5F5')
        cards_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 配置列权重，让卡片均匀分布
        for i in range(3):
            cards_frame.columnconfigure(i, weight=1)

        # 创建统计卡片
        self._create_stats_card(cards_frame, "总观看", stats['total_detections'], '#2196F3', 0, 0)
        self._create_stats_card(cards_frame, "色图次数", stats['nsfw_detections'], '#FF6B6B', 0, 1)
        self._create_stats_card(cards_frame, "健康内容", stats['safe_detections'], '#51CF66', 0, 2)

        if stats['total_detections'] > 0:
            rate = stats['nsfw_detections'] / stats['total_detections'] * 100
            self._create_stats_card(cards_frame, "色图指数", f"{rate:.1f}%", '#FFA726', 1, 0)

        self._create_stats_card(cards_frame, "最高分数", f"{stats['max_nsfw_score']:.3f}", '#9C27B0', 1, 1)
        self._create_stats_card(cards_frame, "平均分数", f"{stats['avg_nsfw_score']:.3f}", '#607D8B', 1, 2)

        # 今日统计
        today_frame = tk.LabelFrame(main_frame, text="今日统计", font=('微软雅黑', 11, 'bold'),
                                    bg='#F5F5F5', relief=tk.GROOVE, borderwidth=2)
        today_frame.pack(fill=tk.X, pady=(0, 10))

        today_cards = tk.Frame(today_frame, bg='#F5F5F5')
        today_cards.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 配置列权重
        for i in range(3):
            today_cards.columnconfigure(i, weight=1)

        self._create_stats_card(today_cards, "今日观看", stats['today_total'], '#2196F3', 0, 0)
        self._create_stats_card(today_cards, "今日色图", stats['today_nsfw'], '#FF6B6B', 0, 1)
        self._create_stats_card(today_cards, "今日健康", stats['today_safe'], '#51CF66', 0, 2)

        # 最近30天趋势（铺满剩余空间）
        trend_frame = tk.LabelFrame(main_frame, text="最近30天趋势", font=('微软雅黑', 11, 'bold'),
                                    bg='#F5F5F5', relief=tk.GROOVE, borderwidth=2)
        trend_frame.pack(fill=tk.BOTH, expand=True)

        # 创建表格
        columns = ('日期', '总计', '色图', '健康', '指数')
        tree = ttk.Treeview(trend_frame, columns=columns, show='headings')

        tree.heading('日期', text='日期')
        tree.heading('总计', text='总计')
        tree.heading('色图', text='色图')
        tree.heading('健康', text='健康')
        tree.heading('指数', text='色图指数')

        tree.column('日期', width=120, anchor=tk.CENTER)
        tree.column('总计', width=100, anchor=tk.CENTER)
        tree.column('色图', width=100, anchor=tk.CENTER)
        tree.column('健康', width=100, anchor=tk.CENTER)
        tree.column('指数', width=120, anchor=tk.CENTER)

        scrollbar = ttk.Scrollbar(trend_frame, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)

        # 填充数据
        for day_stat in daily_stats:
            total = day_stat['total_detections']
            nsfw = day_stat['nsfw_detections']
            safe = day_stat['safe_detections']
            rate = f"{(nsfw / total * 100):.1f}%" if total > 0 else "0%"

            tree.insert('', 'end', values=(day_stat['date'], total, nsfw, safe, rate))

        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, pady=5)

    def _create_stats_card(self, parent, title, value, color, row, col):
        """创建统计卡片（自适应大小）"""
        color_map = {
            '#2196F3': '#1976D2',
            '#FF6B6B': '#D32F2F',
            '#51CF66': '#388E3C',
            '#FFA726': '#F57C00',
            '#9C27B0': '#7B1FA2',
            '#607D8B': '#455A64',
        }
        deep_color = color_map.get(color, color)

        card = tk.Frame(parent, bg=deep_color, relief=tk.RAISED, borderwidth=2)
        card.grid(row=row, column=col, padx=5, pady=5, sticky='nsew')
        
        # 让卡片内容垂直居中
        card.grid_rowconfigure(0, weight=1)
        card.grid_columnconfigure(0, weight=1)
        
        content_frame = tk.Frame(card, bg=deep_color)
        content_frame.grid(row=0, column=0, sticky='nsew')

        tk.Label(content_frame, text=title, font=('微软雅黑', 10), 
                bg=deep_color, fg='white').pack(pady=(12, 5))
        tk.Label(content_frame, text=str(value), font=('Arial', 20, 'bold'), 
                bg=deep_color, fg='white').pack(pady=(0, 12))

    def _show_daily_analysis(self):
        """显示每日分析"""
        analysis_window = tk.Toplevel(self.root)
        analysis_window.title("每日分析")
        analysis_window.geometry("850x700")
        analysis_window.configure(bg='#F5F5F5')

        try:
            icon_path = os.path.join(os.path.dirname(__file__), 'icon.ico')
            if os.path.exists(icon_path):
                analysis_window.iconbitmap(icon_path)
        except:
            pass

        # 标题栏
        title_frame = tk.Frame(analysis_window, bg='#FF9800', height=50)
        title_frame.pack(fill=tk.X)
        title_frame.pack_propagate(False)

        title_label = tk.Label(title_frame, text="📈 每日分析", font=('微软雅黑', 15, 'bold'),
                               bg='#FF9800', fg='white')
        title_label.pack(side=tk.LEFT, padx=20, pady=12)

        # 控制栏
        control_frame = tk.Frame(analysis_window, bg='#F5F5F5')
        control_frame.pack(fill=tk.X, padx=15, pady=10)

        tk.Label(control_frame, text="选择日期:", font=('微软雅黑', 10),
                 bg='#F5F5F5').pack(side=tk.LEFT, padx=5)

        from datetime import timedelta
        date_list = [(datetime.now() - timedelta(days=i)).strftime('%Y-%m-%d') for i in range(30)]

        date_var = tk.StringVar(value=datetime.now().strftime('%Y-%m-%d'))
        date_combo = ttk.Combobox(control_frame, textvariable=date_var, values=date_list,
                                  font=('Arial', 10), width=12, state='readonly')
        date_combo.pack(side=tk.LEFT, padx=5)

        # 主内容区域（铺满）
        content_frame = tk.Frame(analysis_window, bg='#F5F5F5')
        content_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=(5, 15))

        # 查询按钮
        def load_analysis():
            try:
                selected_date = date_var.get()
                analysis = self.db.get_daily_analysis(selected_date)
                self._display_analysis_gui(content_frame, analysis)
            except Exception as e:
                messagebox.showerror("错误", f"加载失败：{e}")

        tk.Button(control_frame, text="查询", command=load_analysis,
                  bg='#4CAF50', fg='white', font=('微软雅黑', 10, 'bold'),
                  padx=20, pady=8, cursor='hand2').pack(side=tk.LEFT, padx=5)

        # 导出PDF按钮
        def export_pdf():
            try:
                from pdf_exporter import PDFExporter
                selected_date = date_var.get()
                analysis = self.db.get_daily_analysis(selected_date)

                filename = f"NSFW_Content_Engagement_{selected_date}.pdf"
                exporter = PDFExporter()

                if exporter.export_daily_report(analysis, filename):
                    messagebox.showinfo("成功", f"报告已导出：{filename}")
                else:
                    messagebox.showerror("失败", "PDF导出失败")
            except ImportError:
                messagebox.showerror("错误", "请先安装 reportlab 库：\npip install reportlab")
            except Exception as e:
                messagebox.showerror("错误", f"导出失败：{e}")

        tk.Button(control_frame, text="📄 导出PDF", command=export_pdf,
                  bg='#FFA500', fg='white', font=('微软雅黑', 10, 'bold'),
                  padx=20, pady=8, cursor='hand2').pack(side=tk.LEFT, padx=5)

        # 加载今日分析
        analysis = self.db.get_daily_analysis()
        self._display_analysis_gui(content_frame, analysis)

    def _display_analysis_gui(self, parent, analysis):
        """显示分析内容（铺满窗口）"""
        # 清空现有内容
        for widget in parent.winfo_children():
            widget.destroy()

        # 基本统计
        basic = analysis['basic_stats']
        stats_frame = tk.LabelFrame(parent, text=f"📊 {analysis['date']} 基本统计",
                                    font=('微软雅黑', 12, 'bold'), bg='#F5F5F5',
                                    relief=tk.GROOVE, borderwidth=2)
        stats_frame.pack(fill=tk.X, pady=(0, 10))

        cards = tk.Frame(stats_frame, bg='#F5F5F5')
        cards.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 配置列权重
        for i in range(4):
            cards.columnconfigure(i, weight=1)

        total = basic['total'] or 0
        nsfw = basic['nsfw_count'] or 0
        safe = total - nsfw

        self._create_stats_card(cards, "总观看", total, '#2196F3', 0, 0)
        self._create_stats_card(cards, "色图", nsfw, '#FF6B6B', 0, 1)
        self._create_stats_card(cards, "健康", safe, '#51CF66', 0, 2)

        if total > 0:
            rate = (nsfw / total * 100)
            self._create_stats_card(cards, "色图指数", f"{rate:.1f}%", '#FFA726', 0, 3)

        # 高能时段
        if analysis['danger_hours']:
            danger_frame = tk.LabelFrame(parent, text="🔥 高能时段 TOP 3",
                                         font=('微软雅黑', 11, 'bold'), bg='#F5F5F5',
                                         relief=tk.GROOVE, borderwidth=2)
            danger_frame.pack(fill=tk.X, padx=10, pady=(0, 8))

            for i, hour_stat in enumerate(analysis['danger_hours'][:3], 1):
                hour = hour_stat['hour']
                count = hour_stat['nsfw_count']

                item_frame = tk.Frame(danger_frame, bg='#FFE5E5', relief=tk.RAISED, borderwidth=1)
                item_frame.pack(fill=tk.X, padx=8, pady=4)

                tk.Label(item_frame, text=f"#{i}", font=('Arial', 13, 'bold'),
                         bg='#FFE5E5', fg='#D32F2F', width=3).pack(side=tk.LEFT, padx=8, pady=8)
                tk.Label(item_frame, text=f"{hour}:00 - {int(hour) + 1}:00",
                         font=('微软雅黑', 10), bg='#FFE5E5').pack(side=tk.LEFT, padx=5)
                tk.Label(item_frame, text=f"{count} 次色图",
                         font=('微软雅黑', 10, 'bold'), bg='#FFE5E5', fg='#D32F2F').pack(side=tk.RIGHT, padx=8)

        # 每小时分布 - 使用剩余空间
        if analysis['hourly_distribution']:
            hourly_frame = tk.LabelFrame(parent, text="⏰ 每小时观看分布",
                                         font=('微软雅黑', 11, 'bold'), bg='#F5F5F5',
                                         relief=tk.GROOVE, borderwidth=2)
            hourly_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

            # 创建表格 - 自适应高度
            columns = ('时段', '总计', '色图', '健康')
            tree = ttk.Treeview(hourly_frame, columns=columns, show='headings')

            tree.heading('时段', text='时段')
            tree.heading('总计', text='总计')
            tree.heading('色图', text='色图')
            tree.heading('健康', text='健康')

            tree.column('时段', width=180, anchor=tk.CENTER)
            tree.column('总计', width=120, anchor=tk.CENTER)
            tree.column('色图', width=120, anchor=tk.CENTER)
            tree.column('健康', width=120, anchor=tk.CENTER)

            h_scrollbar = ttk.Scrollbar(hourly_frame, orient=tk.VERTICAL, command=tree.yview)
            tree.configure(yscrollcommand=h_scrollbar.set)

            for hour_stat in analysis['hourly_distribution']:
                hour = hour_stat['hour']
                total_h = hour_stat['count']
                nsfw_h = hour_stat['nsfw_count'] or 0
                safe_h = total_h - nsfw_h

                tree.insert('', 'end', values=(f"{hour}:00 - {int(hour) + 1}:00", total_h, nsfw_h, safe_h))

            tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
            h_scrollbar.pack(side=tk.RIGHT, fill=tk.Y, pady=5)

    def _clear_records(self):
        """清理旧记录"""
        result = messagebox.askyesno("确认", "确定要清理30天前的记录吗？")
        if result:
            try:
                deleted = self.db.clear_old_records(30)
                messagebox.showinfo("完成", f"已清理 {deleted} 条旧记录")
                self._update_records_list()
            except Exception as e:
                messagebox.showerror("错误", f"清理失败：{e}")

    def _show_settings(self):
        """显示设置窗口"""
        settings_window = tk.Toplevel(self.root)
        settings_window.title("设置")
        settings_window.geometry("520x720")
        settings_window.resizable(False, False)
        settings_window.configure(bg='#F5F5F5')

        # 设置窗口图标
        try:
            icon_path = os.path.join(os.path.dirname(__file__), 'icon.ico')
            if os.path.exists(icon_path):
                settings_window.iconbitmap(icon_path)
        except:
            pass

        # 敏感度设置
        frame1 = tk.Frame(settings_window, bg='#F5F5F5')
        frame1.pack(pady=10, padx=20, fill=tk.X)

        tk.Label(frame1, text="敏感度阈值:", font=('微软雅黑', 11, 'bold'), bg='#F5F5F5').pack(anchor=tk.W)
        tk.Label(frame1, text="(值越大越不敏感，建议 0.5-0.7)", font=('微软雅黑', 9), fg='gray', bg='#F5F5F5').pack(
            anchor=tk.W)

        sensitivity_var = tk.DoubleVar(value=self.app.config.sensitivity)
        sensitivity_scale = tk.Scale(frame1, from_=0.0, to=1.0, resolution=0.01,
                                     orient=tk.HORIZONTAL, variable=sensitivity_var, length=400, bg='#F5F5F5')
        sensitivity_scale.pack(pady=5)

        # 检测间隔设置
        frame2 = tk.Frame(settings_window, bg='#F5F5F5')
        frame2.pack(pady=10, padx=20, fill=tk.X)

        tk.Label(frame2, text="检测间隔(秒):", font=('微软雅黑', 11, 'bold'), bg='#F5F5F5').pack(anchor=tk.W)
        tk.Label(frame2, text="(建议 3-5 秒)", font=('微软雅黑', 9), fg='gray', bg='#F5F5F5').pack(anchor=tk.W)

        interval_var = tk.IntVar(value=self.app.config.check_interval)
        interval_spinbox = tk.Spinbox(frame2, from_=1, to=60, textvariable=interval_var,
                                      font=('微软雅黑', 11), width=10)
        interval_spinbox.pack(pady=5, anchor=tk.W)

        # 警告冷却时间设置
        frame3 = tk.Frame(settings_window, bg='#F5F5F5')
        frame3.pack(pady=10, padx=20, fill=tk.X)

        tk.Label(frame3, text="警告冷却时间(秒):", font=('微软雅黑', 11, 'bold'), bg='#F5F5F5').pack(anchor=tk.W)
        tk.Label(frame3, text="(避免频繁弹窗，建议 30-120 秒)", font=('微软雅黑', 9), fg='gray', bg='#F5F5F5').pack(
            anchor=tk.W)

        cooldown_var = tk.IntVar(value=self.app.config.alert_cooldown)
        cooldown_spinbox = tk.Spinbox(frame3, from_=10, to=300, textvariable=cooldown_var,
                                      font=('微软雅黑', 11), width=10)
        cooldown_spinbox.pack(pady=5, anchor=tk.W)

        # 弹窗开关设置
        frame4 = tk.Frame(settings_window, bg='#F5F5F5')
        frame4.pack(pady=10, padx=20, fill=tk.X)

        popup_var = tk.BooleanVar(value=self.app.config.enable_popup)
        popup_check = tk.Checkbutton(frame4, text="启用色图提示", variable=popup_var,
                                     font=('微软雅黑', 11, 'bold'), bg='#F5F5F5')
        popup_check.pack(anchor=tk.W)
        tk.Label(frame4, text="(关闭后仅记录，不弹窗)", font=('微软雅黑', 9), fg='gray', bg='#F5F5F5').pack(anchor=tk.W)

        # 自动启动监控
        frame5 = tk.Frame(settings_window, bg='#F5F5F5')
        frame5.pack(pady=10, padx=20, fill=tk.X)

        auto_start_var = tk.BooleanVar(value=self.app.config.manager.get('auto_start_monitoring', True))
        auto_start_check = tk.Checkbutton(frame5, text="启动后自动开始监控", variable=auto_start_var,
                                          font=('微软雅黑', 11, 'bold'), bg='#F5F5F5')
        auto_start_check.pack(anchor=tk.W)
        tk.Label(frame5, text="(开启后程序启动即开始监控)", font=('微软雅黑', 9), fg='gray', bg='#F5F5F5').pack(
            anchor=tk.W)

        # 最小化到托盘
        frame6 = tk.Frame(settings_window, bg='#F5F5F5')
        frame6.pack(pady=10, padx=20, fill=tk.X)

        minimize_var = tk.BooleanVar(value=self.app.config.manager.get('minimize_to_tray', True))
        minimize_check = tk.Checkbutton(frame6, text="启动时最小化到托盘", variable=minimize_var,
                                        font=('微软雅黑', 11, 'bold'), bg='#F5F5F5')
        minimize_check.pack(anchor=tk.W)
        tk.Label(frame6, text="(开启后启动时隐藏窗口)", font=('微软雅黑', 9), fg='gray', bg='#F5F5F5').pack(anchor=tk.W)

        def save_settings():
            try:
                # 更新配置对象
                self.app.config.sensitivity = sensitivity_var.get()
                self.app.config.check_interval = interval_var.get()
                self.app.config.alert_cooldown = cooldown_var.get()
                self.app.config.enable_popup = popup_var.get()

                # 使用 manager 的 set 方法保存
                self.app.config.manager.set('sensitivity', sensitivity_var.get())
                self.app.config.manager.set('check_interval', interval_var.get())
                self.app.config.manager.set('alert_cooldown', cooldown_var.get())
                self.app.config.manager.set('enable_popup', popup_var.get())
                self.app.config.manager.set('auto_start_monitoring', auto_start_var.get())
                self.app.config.manager.set('minimize_to_tray', minimize_var.get())

                # 保存到配置文件 - 使用正确的方法名
                self.app.config.manager.save_config()

                popup_status = "启用" if popup_var.get() else "禁用"
                messagebox.showinfo("成功",
                                    f"设置已保存\n\n敏感度: {sensitivity_var.get():.2f}\n检测间隔: {interval_var.get()}秒\n色图提示: {popup_status}")
                settings_window.destroy()
            except Exception as e:
                messagebox.showerror("错误", f"保存设置失败：{e}")
                print(f"保存设置错误: {e}")
                import traceback
                traceback.print_exc()

        # 分隔线
        separator = tk.Frame(settings_window, height=2, bg='#CCCCCC')
        separator.pack(fill=tk.X, padx=20, pady=15)

        # 按钮框架 - 放在窗口底部
        button_frame = tk.Frame(settings_window, bg='#F5F5F5')
        button_frame.pack(pady=15, padx=20)

        tk.Button(button_frame, text="💾 保存", command=save_settings,
                  bg='#4CAF50', fg='white', font=('微软雅黑', 11, 'bold'),
                  padx=35, pady=10, cursor='hand2', relief=tk.RAISED, borderwidth=2).pack(side=tk.LEFT, padx=8)

        tk.Button(button_frame, text="❌ 取消", command=settings_window.destroy,
                  bg='#757575', fg='white', font=('微软雅黑', 11, 'bold'),
                  padx=35, pady=10, cursor='hand2', relief=tk.RAISED, borderwidth=2).pack(side=tk.LEFT, padx=8)

    def update_status(self, nsfw_score, safe_score, is_nsfw):
        """
        更新状态显示

        Args:
            nsfw_score: NSFW 分数
            safe_score: 安全分数
            is_nsfw: 是否为 NSFW 内容
        """
        try:
            self.last_nsfw_score = nsfw_score
            self.last_safe_score = safe_score

            if is_nsfw:
                self.current_status = "danger"
                self.status_canvas.itemconfig(self.status_circle, fill='#F44336', outline='#C62828')
                self.status_canvas.itemconfig(self.status_icon, text="🔥")  # 改为火焰图标
                self.status_canvas.itemconfig(self.status_text, text="色图")
                self.nsfw_score_label.config(fg='#C62828')
                # 闪烁效果
                self.root.after(500, lambda: self.status_canvas.itemconfig(self.status_circle, fill='#EF5350'))
                self.root.after(1000, lambda: self.status_canvas.itemconfig(self.status_circle, fill='#F44336'))
            else:
                self.current_status = "safe"
                self.status_canvas.itemconfig(self.status_circle, fill='#4CAF50', outline='#2E7D32')
                self.status_canvas.itemconfig(self.status_icon, text="😊")  # 改为笑脸图标
                self.status_canvas.itemconfig(self.status_text, text="健康")
                self.nsfw_score_label.config(fg='#388E3C')

            # 显示分数和百分比
            nsfw_percent = nsfw_score * 100
            safe_percent = safe_score * 100

            self.nsfw_score_label.config(text=f"{nsfw_score:.4f} ({nsfw_percent:.1f}%)")
            self.safe_score_label.config(text=f"{safe_score:.4f} ({safe_percent:.1f}%)")
            self.last_check_label.config(text=datetime.now().strftime('%H:%M:%S'))
        except Exception:
            pass

    def _update_loop(self):
        """更新循环"""
        while self.running:
            try:
                # 更新统计信息（每次都更新）
                stats = self.db.get_total_statistics()
                current_total = stats['total_detections']

                # 更新总计统计
                if 'total' in self.stat_labels:
                    self.stat_labels['total'].config(text=str(current_total))
                if 'danger' in self.stat_labels:
                    self.stat_labels['danger'].config(text=str(stats['nsfw_detections']))
                if 'safe' in self.stat_labels:
                    self.stat_labels['safe'].config(text=str(stats['safe_detections']))

                # 更新今日统计
                if 'today' in self.stat_labels:
                    self.stat_labels['today'].config(text=str(stats['today_total']))
                if 'today_nsfw' in self.stat_labels:
                    # 计算今日色图数量（需要从数据库获取）
                    today_nsfw = stats.get('today_nsfw', 0)
                    self.stat_labels['today_nsfw'].config(text=str(today_nsfw))
                if 'today_safe' in self.stat_labels:
                    today_safe = stats.get('today_safe', 0)
                    self.stat_labels['today_safe'].config(text=str(today_safe))

                # 更新戒色面板
                self._update_abstinence_display()

                # 只在有新数据时更新记录列表
                if current_total != self.last_record_count:
                    self._update_records_list()
                    self.last_record_count = current_total

            except Exception as e:
                print(f"GUI 更新错误: {e}")

            time.sleep(2)

    def _update_records_list(self):
        """更新记录列表（智能增量更新，避免闪烁）"""
        try:
            # 如果 records_tree 不存在，直接返回
            if not self.records_tree:
                return

            # 获取最新的记录
            records = self.db.get_recent_records(20)

            if not records:
                return

            # 获取当前显示的记录ID
            current_items = {}
            for item in self.records_tree.get_children():
                values = self.records_tree.item(item)['values']
                if values:
                    current_items[values[0]] = item  # timestamp作为key

            # 检查是否有新记录
            new_records = [r for r in records if r['timestamp'] not in current_items]

            if new_records:
                # 只有新记录时才更新
                # 添加新记录到顶部
                for record in reversed(new_records):
                    timestamp = record['timestamp']
                    status = "🔥 色图" if record['is_nsfw'] else "😴 健康"
                    nsfw_score = f"{record['nsfw_score']:.4f}"
                    safe_score = f"{record['safe_score']:.4f}"

                    tag = 'danger' if record['is_nsfw'] else 'safe'

                    self.records_tree.insert('', 0, values=(timestamp, status, nsfw_score, safe_score), tags=(tag,))

                # 保持最多20条记录
                items = self.records_tree.get_children()
                if len(items) > 20:
                    for item in items[20:]:
                        self.records_tree.delete(item)

        except Exception as e:
            print(f"更新记录列表错误: {e}")

    def _create_tray_icon(self):
        """创建系统托盘图标"""
        try:
            import pystray
            from PIL import Image

            # 使用现有的 icon.ico 文件
            icon_path = os.path.join(os.path.dirname(__file__), 'icon.ico')
            icon_image = None

            # 尝试加载图标文件
            if os.path.exists(icon_path):
                try:
                    icon_image = Image.open(icon_path)
                    print(f"已加载托盘图标: {icon_path}")
                except Exception as e:
                    print(f"加载图标文件失败: {e}")
                    icon_image = None

            # 如果图标加载失败或不存在，创建默认图标
            if icon_image is None:
                print("使用默认图标")
                icon_image = Image.new('RGB', (64, 64), color='#FFD700')
                from PIL import ImageDraw
                draw = ImageDraw.Draw(icon_image)
                draw.ellipse([8, 8, 56, 56], fill='#FF69B4', outline='#FF1493', width=3)

            # 创建菜单
            menu = pystray.Menu(
                pystray.MenuItem('显示窗口', self._show_window, default=True),
                pystray.MenuItem('隐藏窗口', self._minimize_to_tray),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem('退出程序', self._quit_app)
            )

            # 创建托盘图标
            self.tray_icon = pystray.Icon(
                "nsfw-content-engagement-tracker",
                icon_image,
                "NSFW Content Engagement Tracker\n双击显示窗口",
                menu
            )

            # 在后台线程运行托盘图标
            threading.Thread(target=self.tray_icon.run, daemon=True).start()
            print("系统托盘图标已创建成功")

        except ImportError:
            print("未安装 pystray 或 Pillow 库，无法创建托盘图标")
            print("请运行: pip install pystray Pillow")
            self.tray_icon = None
        except Exception as e:
            print(f"创建托盘图标失败: {e}")
            import traceback
            traceback.print_exc()
            self.tray_icon = None

    def _show_window(self, icon=None, item=None):
        """显示窗口"""
        self.root.deiconify()  # 显示窗口
        self.root.lift()  # 提升到最前
        self.root.focus_force()  # 强制获取焦点
        print("窗口已显示")

    def _on_window_close(self):
        """窗口关闭事件（根据配置决定行为）"""
        minimize_to_tray = self.app.config.manager.get('minimize_to_tray', True)

        if minimize_to_tray:
            # 最小化到托盘
            self.root.withdraw()
            print("窗口已最小化到托盘")
        else:
            # 直接退出
            self._quit_app()

    def _minimize_to_tray(self, icon=None, item=None):
        """最小化到托盘"""
        self.root.withdraw()
        print("窗口已最小化到托盘")

    def _quit_app(self, icon=None, item=None):
        """退出程序"""
        if messagebox.askokcancel("退出", "确定要退出监控系统吗？"):
            self.running = False
            if self.tray_icon:
                self.tray_icon.stop()
            self.root.destroy()
            if hasattr(self.app, 'exit_program'):
                self.app.exit_program()

    def _show_detection_records_window(self):
        """显示检测记录弹窗"""
        records_window = tk.Toplevel(self.root)
        records_window.title("检测记录详情")
        records_window.geometry("900x600")
        records_window.configure(bg='#f8f9fa')

        try:
            icon_path = os.path.join(os.path.dirname(__file__), 'icon.ico')
            if os.path.exists(icon_path):
                records_window.iconbitmap(icon_path)
        except:
            pass

        # 标题
        title_frame = tk.Frame(records_window, bg='#FFFFFF', height=60)
        title_frame.pack(fill=tk.X)
        title_frame.pack_propagate(False)

        tk.Label(title_frame, text="📊 最近检测记录",
                 font=('微软雅黑', 16, 'bold'),
                 bg='#FFFFFF', fg='#212121').pack(side=tk.LEFT, padx=20, pady=15)

        # 时间筛选区域
        filter_frame = tk.Frame(records_window, bg='#FFFFFF')
        filter_frame.pack(fill=tk.X, padx=20, pady=10)

        tk.Label(filter_frame, text="时间范围:", font=('微软雅黑', 10),
                 bg='#FFFFFF').pack(side=tk.LEFT, padx=(0, 10))

        # 时间选择（默认7天）
        from datetime import datetime, timedelta
        time_options = [
            ("最近1小时", 1),
            ("最近6小时", 6),
            ("最近24小时", 24),
            ("最近7天", 24 * 7),
            ("全部", None)
        ]

        selected_hours = tk.IntVar(value=24 * 7)  # 默认7天

        for text, hours in time_options:
            tk.Radiobutton(filter_frame, text=text, variable=selected_hours, value=hours if hours else 999999,
                           font=('微软雅黑', 9), bg='#FFFFFF',
                           command=lambda: load_records()).pack(side=tk.LEFT, padx=5)

        # 统计信息（占位，稍后动态更新）
        stats_frame = tk.Frame(records_window, bg='#FFFFFF')
        stats_frame.pack(fill=tk.X, padx=20, pady=10)

        # 记录列表
        list_frame = tk.Frame(records_window, bg='#f8f9fa')
        list_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

        # 创建表格
        columns = ('时间', '状态', '色图指数', '健康指数')
        tree = ttk.Treeview(list_frame, columns=columns, show='headings', height=15)

        tree.heading('时间', text='检测时间')
        tree.heading('状态', text='状态')
        tree.heading('色图指数', text='色图指数')
        tree.heading('健康指数', text='健康指数')

        tree.column('时间', width=180, anchor='center')
        tree.column('状态', width=100, anchor='center')
        tree.column('色图指数', width=200, anchor='center')
        tree.column('健康指数', width=200, anchor='center')

        # 添加滚动条
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscroll=scrollbar.set)

        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # 配置标签颜色
        tree.tag_configure('danger', background='#FFEBEE', foreground='#C62828')
        tree.tag_configure('safe', background='#E8F5E9', foreground='#2E7D32')

        # 加载数据函数
        def load_records():
            # 清空现有数据
            for item in tree.get_children():
                tree.delete(item)

            # 获取选中的时间范围
            hours = selected_hours.get()
            
            # 根据时间范围过滤记录
            if hours == 999999:  # 全部
                records = self.db.get_recent_records(1000)
            else:
                # 计算时间范围
                cutoff_time = datetime.now() - timedelta(hours=hours)
                cutoff_str = cutoff_time.strftime('%Y-%m-%d %H:%M:%S')
                
                # 获取记录并过滤
                all_records = self.db.get_recent_records(1000)
                records = [r for r in all_records if r['timestamp'] >= cutoff_str]

            # 显示记录
            for record in records:
                timestamp = record['timestamp']
                status = "🔥 色图" if record['is_nsfw'] else "😴 健康"
                nsfw_score = f"{record['nsfw_score']:.4f} ({record['nsfw_score'] * 100:.1f}%)"
                safe_score = f"{record['safe_score']:.4f} ({record['safe_score'] * 100:.1f}%)"

                tag = 'danger' if record['is_nsfw'] else 'safe'
                tree.insert('', tk.END, values=(timestamp, status, nsfw_score, safe_score), tags=(tag,))
            
            # 更新统计信息（显示当前筛选范围的统计）
            total = len(records)
            nsfw_count = sum(1 for r in records if r['is_nsfw'])
            safe_count = total - nsfw_count
            
            stats_text = f"当前范围: 总计 {total}  |  色图 {nsfw_count}  |  健康 {safe_count}"
            
            # 更新统计标签
            for widget in stats_frame.winfo_children():
                widget.destroy()
            
            tk.Label(stats_frame, text=stats_text, font=('微软雅黑', 11),
                     bg='#FFFFFF', fg='#424242').pack(pady=5)
            
            if total > 0:
                avg_nsfw = nsfw_count / total
                avg_safe = safe_count / total
                avg_text = f"占比 - 色图: {avg_nsfw * 100:.1f}%  |  健康: {avg_safe * 100:.1f}%"
                tk.Label(stats_frame, text=avg_text, font=('微软雅黑', 10),
                         bg='#FFFFFF', fg='#757575').pack()

        # 初始加载
        load_records()

        # 刷新按钮
        btn_frame = tk.Frame(records_window, bg='#f8f9fa')
        btn_frame.pack(pady=10)

        tk.Button(btn_frame, text="🔄 刷新", command=load_records,
                  bg='#2196F3', fg='white', font=('微软雅黑', 10),
                  padx=20, pady=8, cursor='hand2', relief=tk.FLAT).pack(side=tk.LEFT, padx=5)

        tk.Button(btn_frame, text="关闭", command=records_window.destroy,
                  bg='#757575', fg='white', font=('微软雅黑', 10),
                  padx=20, pady=8, cursor='hand2', relief=tk.FLAT).pack(side=tk.LEFT, padx=5)

    def _quick_scan(self):
        """快速扫描"""
        messagebox.showinfo("快速扫描", "立即执行一次屏幕检测...")

    def _on_relapse_click(self):
        """开冲/开始戒色按钮点击事件"""
        current = self.abstinence.get_current_period()

        # 如果没有活跃周期，这是"开始戒色"按钮
        if current is None:
            result = messagebox.askyesno(
                "开始戒色",
                "准备好开始新的戒色征程了吗？\n\n点击\"是\"开始记录。",
                icon='question'
            )

            if result:
                # 开始新周期
                self.abstinence.start_new_period()

                # 更新显示
                self._update_abstinence_display()

                messagebox.showinfo("已开始", "戒色记录已开始！加油！💪")
        else:
            # 有活跃周期，这是"开冲"按钮
            result = messagebox.askyesno(
                "确认开冲",
                f"当前已坚持 {current['days']} 天\n\n确定要重置戒色记录吗？",
                icon='warning'
            )

            if result:
                # 记录破戒
                self.abstinence.record_relapse("用户主动开冲")

                # 更新显示
                self._update_abstinence_display()

                messagebox.showinfo("已重置", "戒色记录已重置。休息一下，准备好了再点击\"开始戒色\"！")

    def _show_abstinence_history(self):
        """显示戒色历史记录窗口"""
        history_window = tk.Toplevel(self.root)
        history_window.title("戒色历史记录")
        history_window.geometry("650x500")
        history_window.configure(bg='#f8f9fa')

        try:
            icon_path = os.path.join(os.path.dirname(__file__), 'icon.ico')
            if os.path.exists(icon_path):
                history_window.iconbitmap(icon_path)
        except:
            pass

        title_frame = tk.Frame(history_window, bg='#FFF3E0', height=45)
        title_frame.pack(fill=tk.X)
        title_frame.pack_propagate(False)

        tk.Label(title_frame, text="📜 戒色历史记录",
                 font=('微软雅黑', 13, 'bold'),
                 bg='#FFF3E0', fg='#E65100').pack(pady=10)

        # 统计摘要（紧凑，无下方留白）
        stats = self.abstinence.get_statistics()
        summary_frame = tk.Frame(history_window, bg='#FFFFFF', relief=tk.GROOVE, borderwidth=2)
        summary_frame.pack(fill=tk.X, padx=15, pady=(8, 0))

        summary_text = f"总周期: {stats['total_periods']} 次  |  " \
                       f"平均坚持: {stats['avg_days']} 天  |  " \
                       f"最长记录: {stats['max_days']} 天  |  " \
                       f"总检测: {stats['total_nsfw']} 次"

        tk.Label(summary_frame, text=summary_text, font=('微软雅黑', 9),
                 bg='#FFFFFF', fg='#424242').pack(pady=8)

        # AI健康管家按钮（新增）
        ai_frame = tk.Frame(history_window, bg='#f8f9fa')
        ai_frame.pack(fill=tk.X, padx=15, pady=(8, 0))

        def ask_ai_health_manager():
            """生成AI健康管家询问语句"""
            current = self.abstinence.get_current_period()
            history = self.abstinence.get_history(10)

            # 获取今日统计
            db_stats = self.db.get_total_statistics()
            today_total = db_stats.get('today_total', 0)
            today_nsfw = db_stats.get('today_nsfw', 0)

            if current:
                days = current['days']
                nsfw_count = current['nsfw_count']
                start_date = current['start_date'][:10] if current['start_date'] else '未知'

                # 计算平均每天的色图次数
                avg_per_day = round(nsfw_count / max(days, 1), 1)

                # 构建详细的询问语句
                ai_query = f"""【戒色健康咨询】

📊 当前状态：
- 戒色天数：{days}天（开始日期：{start_date}）
- 本周期色图检测：{nsfw_count}次（平均每天{avg_per_day}次）
- 今日检测：总计{today_total}次，其中色图{today_nsfw}次

📈 历史数据：
- 历史最佳记录：{stats['max_days']}天
- 平均坚持时长：{stats['avg_days']}天
- 总周期数：{stats['total_periods']}次
- 累计色图检测：{stats['total_nsfw']}次

❓ 我的问题：
1. 根据我目前的戒色进度（{days}天），请评估我的状态并给出专业建议
2. 本周期检测到{nsfw_count}次色图内容，这个频率是否正常？如何改善？
3. 我的历史最佳是{stats['max_days']}天，如何突破这个记录？
4. 请提供具体的行动计划和心理调节方法
5. 如果遇到诱惑或想要放弃时，应该如何应对？

请作为专业的健康管家，给我详细的分析、建议和鼓励。谢谢！"""
            else:
                # 分析历史数据
                if history:
                    recent_avg = sum(r['days_lasted'] for r in history[:5]) / min(len(history), 5)
                    recent_avg = round(recent_avg, 1)
                else:
                    recent_avg = 0

                ai_query = f"""【戒色计划咨询】

📊 我的情况：
- 状态：准备开始新的戒色计划
- 今日检测：总计{today_total}次，其中色图{today_nsfw}次

📈 历史数据：
- 历史最佳记录：{stats['max_days']}天
- 平均坚持时长：{stats['avg_days']}天
- 最近5次平均：{recent_avg}天
- 总尝试次数：{stats['total_periods']}次
- 累计色图检测：{stats['total_nsfw']}次

❓ 我的问题：
1. 根据我的历史数据，请分析我之前失败的可能原因
2. 如何制定一个切实可行的戒色计划？
3. 我的历史最佳是{stats['max_days']}天，如何在新周期中突破这个记录？
4. 请提供详细的准备工作和注意事项
5. 如何建立长期的自律习惯和健康生活方式？
6. 推荐一些有效的替代活动和兴趣爱好

请作为专业的健康管家，给我全面的分析、详细的计划和真诚的鼓励。谢谢！"""

            ai_window = tk.Toplevel(history_window)
            ai_window.title("询问AI健康管家")
            ai_window.geometry("650x450")
            ai_window.configure(bg='#f8f9fa')

            try:
                icon_path = os.path.join(os.path.dirname(__file__), 'icon.ico')
                if os.path.exists(icon_path):
                    ai_window.iconbitmap(icon_path)
            except:
                pass

            tk.Label(ai_window, text="🤖 AI健康管家询问语句",
                     font=('微软雅黑', 12, 'bold'),
                     bg='#f8f9fa', fg='#1976D2').pack(pady=10)

            tk.Label(ai_window, text="复制下方文字，粘贴到AI对话框中询问：",
                     font=('微软雅黑', 9),
                     bg='#f8f9fa', fg='#616161').pack(pady=5)

            # 文本框显示询问语句（带滚动条）
            text_frame = tk.Frame(ai_window, bg='#FFFFFF', relief=tk.GROOVE, borderwidth=2)
            text_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

            # 添加滚动条
            scrollbar = tk.Scrollbar(text_frame)
            scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

            text_widget = tk.Text(text_frame, font=('微软雅黑', 9), wrap=tk.WORD,
                                  bg='#FFFFFF', fg='#212121', yscrollcommand=scrollbar.set)
            text_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
            scrollbar.config(command=text_widget.yview)

            text_widget.insert('1.0', ai_query)
            text_widget.config(state=tk.NORMAL)  # 允许选择和复制

            # 按钮
            btn_frame = tk.Frame(ai_window, bg='#f8f9fa')
            btn_frame.pack(pady=10)

            def copy_to_clipboard():
                ai_window.clipboard_clear()
                ai_window.clipboard_append(ai_query)
                messagebox.showinfo("已复制", "询问语句已复制到剪贴板！")

            tk.Button(btn_frame, text="📋 复制到剪贴板", command=copy_to_clipboard,
                      bg='#4CAF50', fg='white', font=('微软雅黑', 10, 'bold'),
                      padx=20, pady=8, cursor='hand2').pack(side=tk.LEFT, padx=5)

            tk.Button(btn_frame, text="关闭", command=ai_window.destroy,
                      bg='#757575', fg='white', font=('微软雅黑', 10),
                      padx=20, pady=8, cursor='hand2').pack(side=tk.LEFT, padx=5)

        tk.Button(ai_frame, text="🤖 询问AI健康管家", command=ask_ai_health_manager,
                  bg='#2196F3', fg='white', font=('微软雅黑', 10, 'bold'),
                  padx=20, pady=8, cursor='hand2', relief=tk.FLAT).pack()

        # 历史记录列表（紧凑，无下方留白）
        list_frame = tk.Frame(history_window, bg='#f8f9fa')
        list_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=(8, 0))

        # 创建表格（紧凑）
        columns = ('周期', '开始日期', '结束日期', '坚持天数', '色图次数', '状态')
        tree = ttk.Treeview(list_frame, columns=columns, show='headings', height=12)

        # 设置列
        tree.heading('周期', text='周期')
        tree.heading('开始日期', text='开始日期')
        tree.heading('结束日期', text='结束日期')
        tree.heading('坚持天数', text='坚持天数')
        tree.heading('色图次数', text='色图次数')
        tree.heading('状态', text='状态')

        tree.column('周期', width=50, anchor='center')
        tree.column('开始日期', width=150, anchor='center')
        tree.column('结束日期', width=150, anchor='center')
        tree.column('坚持天数', width=80, anchor='center')
        tree.column('色图次数', width=80, anchor='center')
        tree.column('状态', width=80, anchor='center')

        # 添加滚动条
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscroll=scrollbar.set)

        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # 加载历史数据（包含正在进行中的记录）
        history = self.abstinence.get_history(50, include_active=True)
        for idx, record in enumerate(history, 1):
            if record['status'] == 'active':
                status_text = "进行中"
            elif record['status'] == 'relapsed':
                status_text = "破戒"
            else:
                status_text = "完成"

            tree.insert('', tk.END, values=(
                idx,
                record['start_date'][:16] if record['start_date'] else '--',
                record['end_date'][:16] if record['end_date'] != '进行中' and record['end_date'] else record[
                    'end_date'],
                f"{record['days_lasted']} 天",
                f"{record['nsfw_count']} 次",
                status_text
            ))

        # 底部按钮区域
        button_frame = tk.Frame(history_window, bg='#f8f9fa')
        button_frame.pack(pady=(8, 8))

        def export_selected_records():
            """导出选中的记录"""
            selected_items = tree.selection()

            if not selected_items:
                messagebox.showwarning("提示", "请先选择要导出的记录！\n\n提示：按住Ctrl键可以多选")
                return

            # 获取选中的记录
            selected_records = []
            for item in selected_items:
                values = tree.item(item)['values']
                idx = values[0] - 1  # 索引从0开始
                if idx < len(history):
                    selected_records.append(history[idx])

            if not selected_records:
                messagebox.showerror("错误", "未找到选中的记录")
                return

            # 导出PDF
            try:
                from pdf_exporter import PDFExporter

                filename = f"戒色记录_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
                exporter = PDFExporter()

                if exporter.export_abstinence_report(selected_records, stats, filename):
                    messagebox.showinfo("成功", f"已导出 {len(selected_records)} 条记录到：\n{filename}")
                else:
                    messagebox.showerror("失败", "PDF导出失败，请查看控制台错误信息")
            except ImportError:
                messagebox.showerror("错误", "请先安装 reportlab 库：\npip install reportlab")
            except Exception as e:
                messagebox.showerror("错误", f"导出失败：{e}")

        def export_all_records():
            """导出全部记录"""
            if not history:
                messagebox.showwarning("提示", "暂无戒色记录可导出")
                return

            result = messagebox.askyesno("确认", f"确定要导出全部 {len(history)} 条记录吗？")
            if not result:
                return

            # 导出PDF
            try:
                from pdf_exporter import PDFExporter

                filename = f"戒色记录_全部_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
                exporter = PDFExporter()

                if exporter.export_abstinence_report(history, stats, filename):
                    messagebox.showinfo("成功", f"已导出全部 {len(history)} 条记录到：\n{filename}")
                else:
                    messagebox.showerror("失败", "PDF导出失败，请查看控制台错误信息")
            except ImportError:
                messagebox.showerror("错误", "请先安装 reportlab 库：\npip install reportlab")
            except Exception as e:
                messagebox.showerror("错误", f"导出失败：{e}")

        # 导出选中按钮
        tk.Button(button_frame, text="📄 导出选中", command=export_selected_records,
                  bg='#4CAF50', fg='white', font=('微软雅黑', 9, 'bold'),
                  padx=20, pady=6, cursor='hand2').pack(side=tk.LEFT, padx=5)

        # 导出全部按钮
        tk.Button(button_frame, text="📋 导出全部", command=export_all_records,
                  bg='#2196F3', fg='white', font=('微软雅黑', 9, 'bold'),
                  padx=20, pady=6, cursor='hand2').pack(side=tk.LEFT, padx=5)

        # 关闭按钮
        tk.Button(button_frame, text="关闭", command=history_window.destroy,
                  bg='#757575', fg='white', font=('微软雅黑', 9),
                  padx=25, pady=6, cursor='hand2').pack(side=tk.LEFT, padx=5)

    def _update_abstinence_display(self):
        """更新戒色面板显示"""
        try:
            # 获取当前周期信息
            current = self.abstinence.get_current_period()
            stats = self.abstinence.get_statistics()

            if current is None:
                self.abstinence_days_label.config(text="--")
                self.abstinence_start_label.config(text="未开始")

                # 更新统计数据
                if 'period_nsfw_label' in dir(self):
                    self.period_nsfw_label.config(text="0")
                if 'best_record_label' in dir(self):
                    self.best_record_label.config(text=str(stats['max_days']))
                if 'avg_days_label' in dir(self):
                    self.avg_days_label.config(text=str(stats['avg_days']))

                # 显示"开始戒色"按钮
                self.relapse_button.config(
                    text="开始戒色",
                    bg='#388E3C',  # 绿色
                    activebackground='#2E7D32'
                )
                return

            # 有活跃周期，正常显示
            days = current['days']
            self.abstinence_days_label.config(text=str(days))

            # 更新开始时间（显示日期和时间）
            if current['start_date']:
                start_datetime = current['start_date']  # 格式: YYYY-MM-DD HH:MM:SS
                # 提取日期和时间
                date_part = start_datetime[:10]  # YYYY-MM-DD
                time_part = start_datetime[11:16]  # HH:MM
                self.abstinence_start_label.config(text=f"开始: {date_part} {time_part}")
            else:
                self.abstinence_start_label.config(text="开始: --")

            # 显示"开冲"按钮
            self.relapse_button.config(
                text="开冲",
                bg='#D32F2F',  # 红色
                activebackground='#B71C1C'
            )

            # 更新本周期色图次数（只更新数字）
            self.period_nsfw_label.config(text=str(current['nsfw_count']))

            # 更新历史最佳（只更新数字）
            self.best_record_label.config(text=str(stats['max_days']))

            # 更新平均坚持（只更新数字）
            self.avg_days_label.config(text=str(stats['avg_days']))

        except Exception as e:
            print(f"更新戒色显示失败: {e}")

    def run(self):
        """运行 GUI"""
        self.root.mainloop()
