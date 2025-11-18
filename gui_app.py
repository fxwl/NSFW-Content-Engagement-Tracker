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
        
        # 创建主窗口
        self.root = tk.Tk()
        self.root.title("NSFW Content Engagement Tracker v1.0")
        
        # 获取屏幕尺寸并设置合适的窗口大小
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        
        # 根据屏幕大小设置窗口尺寸（占屏幕的70%）
        window_width = min(1050, int(screen_width * 0.7))
        window_height = min(820, int(screen_height * 0.7))
        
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
        
        # 设置窗口最小尺寸（适应小屏幕）
        min_width = min(800, int(screen_width * 0.5))
        min_height = min(600, int(screen_height * 0.5))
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
        """创建界面组件"""
        # 顶部状态区域
        self._create_status_panel()
        
        # 中间统计区域
        self._create_statistics_panel()
        
        # 底部控制区域
        self._create_control_panel()
        
        # 记录列表区域
        self._create_records_panel()
    
    def _create_status_panel(self):
        """创建状态显示面板"""
        status_frame = tk.Frame(self.root, relief=tk.GROOVE, borderwidth=2, bg='#FFFFFF')
        status_frame.pack(fill=tk.BOTH, padx=15, pady=15)
        # 不固定高度，让它自适应
        
        # 状态指示器（大圆圈）
        self.status_canvas = tk.Canvas(status_frame, width=150, height=150, bg='#FFFFFF', highlightthickness=0)
        self.status_canvas.pack(side=tk.LEFT, padx=20, pady=20)
        
        # 绘制圆圈 - 使用高对比度颜色
        self.status_circle = self.status_canvas.create_oval(10, 10, 140, 140, fill='#4CAF50', outline='#2E7D32', width=3)
        self.status_text = self.status_canvas.create_text(75, 75, text="安全", font=('微软雅黑', 20, 'bold'), fill='white')
        
        # 右侧信息区域
        info_frame = tk.Frame(status_frame, bg='#FFFFFF')
        info_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10)
        
        # 状态标题 - 高对比度
        tk.Label(info_frame, text="NSFW Content Engagement", font=('微软雅黑', 16, 'bold'), 
                fg='#D81B60', bg='#FFFFFF').pack(anchor=tk.W, pady=5)
        
        # 监控状态
        status_info_frame = tk.Frame(info_frame, bg='#FFFFFF')
        status_info_frame.pack(anchor=tk.W, pady=5)
        tk.Label(status_info_frame, text="监控状态:", font=('微软雅黑', 11), 
                bg='#FFFFFF', fg='#212121').pack(side=tk.LEFT)
        self.monitor_status_label = tk.Label(status_info_frame, text="已停止", 
                                             font=('微软雅黑', 11, 'bold'), fg='#D32F2F', bg='#FFFFFF')
        self.monitor_status_label.pack(side=tk.LEFT, padx=5)
        
        # 最后检测时间
        time_frame = tk.Frame(info_frame, bg='#FFFFFF')
        time_frame.pack(anchor=tk.W, pady=5)
        tk.Label(time_frame, text="最后检测:", font=('微软雅黑', 10), 
                bg='#FFFFFF', fg='#616161').pack(side=tk.LEFT)
        self.last_check_label = tk.Label(time_frame, text="未开始", 
                                         font=('微软雅黑', 10), bg='#FFFFFF', fg='#212121')
        self.last_check_label.pack(side=tk.LEFT, padx=5)
        
        # 色图指数
        nsfw_frame = tk.Frame(info_frame, bg='#FFFFFF')
        nsfw_frame.pack(anchor=tk.W, pady=5)
        tk.Label(nsfw_frame, text="色图指数:", font=('微软雅黑', 10), 
                bg='#FFFFFF', fg='#616161').pack(side=tk.LEFT)
        self.nsfw_score_label = tk.Label(nsfw_frame, text="0.0000", 
                                         font=('Arial', 11, 'bold'), bg='#FFFFFF', fg='#D32F2F')
        self.nsfw_score_label.pack(side=tk.LEFT, padx=5)
        
        # 健康指数
        safe_frame = tk.Frame(info_frame, bg='#FFFFFF')
        safe_frame.pack(anchor=tk.W, pady=5)
        tk.Label(safe_frame, text="健康指数:", font=('微软雅黑', 10), 
                bg='#FFFFFF', fg='#616161').pack(side=tk.LEFT)
        self.safe_score_label = tk.Label(safe_frame, text="0.0000", 
                                         font=('Arial', 11, 'bold'), bg='#FFFFFF', fg='#388E3C')
        self.safe_score_label.pack(side=tk.LEFT, padx=5)
    
    def _create_statistics_panel(self):
        """创建统计信息面板"""
        stats_frame = tk.LabelFrame(self.root, text="统计信息", font=('Arial', 12, 'bold'), relief=tk.GROOVE, borderwidth=2)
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
            'total': {'bg': '#1976D2', 'fg': '#FFFFFF'},      # 深蓝 - 白字
            'danger': {'bg': '#D32F2F', 'fg': '#FFFFFF'},     # 深红 - 白字
            'safe': {'bg': '#388E3C', 'fg': '#FFFFFF'},       # 深绿 - 白字
            'today': {'bg': '#F57C00', 'fg': '#FFFFFF'}       # 深橙 - 白字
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
        """创建控制面板"""
        control_frame = tk.Frame(self.root)
        control_frame.pack(fill=tk.X, padx=10, pady=5)
        
        # 左侧按钮
        left_buttons = tk.Frame(control_frame)
        left_buttons.pack(side=tk.LEFT)
        
        self.start_button = tk.Button(left_buttons, text="▶ 开始监控", command=self._start_monitoring,
                                       bg='#4CAF50', fg='white', font=('微软雅黑', 11, 'bold'),
                                       padx=20, pady=12, relief=tk.RAISED, cursor='hand2',
                                       activebackground='#45A049', borderwidth=3)
        self.start_button.pack(side=tk.LEFT, padx=5)
        
        self.stop_button = tk.Button(left_buttons, text="⏸ 停止监控", command=self._stop_monitoring,
                                      bg='#9E9E9E', fg='white', font=('微软雅黑', 11, 'bold'),
                                      padx=20, pady=12, relief=tk.SUNKEN, state=tk.DISABLED, cursor='hand2',
                                      activebackground='#E53935', borderwidth=1)
        self.stop_button.pack(side=tk.LEFT, padx=5)
        
        tk.Button(left_buttons, text="🔽 最小化", command=self._minimize_to_tray,
                  bg='#9E9E9E', fg='white', font=('Arial', 11, 'bold'),
                  padx=20, pady=12, relief=tk.RAISED, cursor='hand2').pack(side=tk.LEFT, padx=5)
        
        # 右侧按钮
        right_buttons = tk.Frame(control_frame)
        right_buttons.pack(side=tk.RIGHT)
        
        tk.Button(right_buttons, text="📊 查看统计", command=self._show_statistics,
                  font=('Arial', 11), padx=18, pady=10, cursor='hand2',
                  bg='#2196F3', fg='white', relief=tk.RAISED).pack(side=tk.LEFT, padx=5)
        
        tk.Button(right_buttons, text="📈 每日分析", command=self._show_daily_analysis,
                  font=('Arial', 11), padx=18, pady=10, cursor='hand2',
                  bg='#FF9800', fg='white', relief=tk.RAISED).pack(side=tk.LEFT, padx=5)
        
        tk.Button(right_buttons, text="⚙ 设置", command=self._show_settings,
                  font=('Arial', 11), padx=18, pady=10, cursor='hand2',
                  bg='#607D8B', fg='white', relief=tk.RAISED).pack(side=tk.LEFT, padx=5)
    
    def _create_records_panel(self):
        """创建记录列表面板"""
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
        if messagebox.askyesno("确认", "确定要清空所有显示的记录吗？\n（数据库中的记录不会被删除）"):
            for item in self.records_tree.get_children():
                self.records_tree.delete(item)
            self.last_record_count = 0
            messagebox.showinfo("完成", "记录列表已清空")
    
    def _show_statistics(self):
        """显示详细统计（图形化界面）"""
        stats_window = tk.Toplevel(self.root)
        stats_window.title("详细统计")
        stats_window.geometry("700x650")
        stats_window.configure(bg='#F5F5F5')
        
        # 设置窗口图标
        try:
            icon_path = os.path.join(os.path.dirname(__file__), 'icon.ico')
            if os.path.exists(icon_path):
                stats_window.iconbitmap(icon_path)
        except:
            pass
        
        stats = self.db.get_total_statistics()
        daily_stats = self.db.get_daily_statistics(30)  # 最近30天
        
        # 标题
        title_frame = tk.Frame(stats_window, bg='#2196F3', height=60)
        title_frame.pack(fill=tk.X)
        title_frame.pack_propagate(False)
        tk.Label(title_frame, text="📊 详细统计", font=('微软雅黑', 18, 'bold'),
                bg='#2196F3', fg='white').pack(pady=15)
        
        # 主容器
        main_frame = tk.Frame(stats_window, bg='#F5F5F5')
        main_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=15)
        
        # 总体统计卡片
        overall_frame = tk.LabelFrame(main_frame, text="总体统计", font=('微软雅黑', 12, 'bold'),
                                      bg='#F5F5F5', relief=tk.GROOVE, borderwidth=2)
        overall_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 统计卡片网格
        cards_frame = tk.Frame(overall_frame, bg='#F5F5F5')
        cards_frame.pack(fill=tk.X, padx=10, pady=10)
        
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
        today_frame = tk.LabelFrame(main_frame, text="今日统计", font=('微软雅黑', 12, 'bold'),
                                    bg='#F5F5F5', relief=tk.GROOVE, borderwidth=2)
        today_frame.pack(fill=tk.X, pady=(0, 10))
        
        today_cards = tk.Frame(today_frame, bg='#F5F5F5')
        today_cards.pack(fill=tk.X, padx=10, pady=10)
        
        self._create_stats_card(today_cards, "今日观看", stats['today_total'], '#2196F3', 0, 0)
        self._create_stats_card(today_cards, "今日色图", stats['today_nsfw'], '#FF6B6B', 0, 1)
        self._create_stats_card(today_cards, "今日健康", stats['today_safe'], '#51CF66', 0, 2)
        
        # 最近30天趋势
        trend_frame = tk.LabelFrame(main_frame, text="最近30天趋势", font=('微软雅黑', 12, 'bold'),
                                    bg='#F5F5F5', relief=tk.GROOVE, borderwidth=2)
        trend_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建表格
        columns = ('日期', '总计', '色图', '健康', '指数')
        tree = ttk.Treeview(trend_frame, columns=columns, show='headings', height=10)
        
        tree.heading('日期', text='日期')
        tree.heading('总计', text='总计')
        tree.heading('色图', text='色图')
        tree.heading('健康', text='健康')
        tree.heading('指数', text='色图指数')
        
        tree.column('日期', width=100, anchor=tk.CENTER)
        tree.column('总计', width=80, anchor=tk.CENTER)
        tree.column('色图', width=80, anchor=tk.CENTER)
        tree.column('健康', width=80, anchor=tk.CENTER)
        tree.column('指数', width=100, anchor=tk.CENTER)
        
        scrollbar = ttk.Scrollbar(trend_frame, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        
        # 填充数据
        for day_stat in daily_stats:
            total = day_stat['total_detections']
            nsfw = day_stat['nsfw_detections']
            safe = day_stat['safe_detections']
            rate = f"{(nsfw/total*100):.1f}%" if total > 0 else "0%"
            
            tree.insert('', 'end', values=(day_stat['date'], total, nsfw, safe, rate))
        
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, pady=5)
    
    def _create_stats_card(self, parent, title, value, color, row, col):
        """创建统计卡片（高对比度）"""
        # 使用更深的颜色确保对比度
        color_map = {
            '#2196F3': '#1976D2',  # 蓝色
            '#FF6B6B': '#D32F2F',  # 红色
            '#51CF66': '#388E3C',  # 绿色
            '#FFA726': '#F57C00',  # 橙色
            '#9C27B0': '#7B1FA2',  # 紫色
            '#607D8B': '#455A64',  # 灰色
        }
        deep_color = color_map.get(color, color)
        
        card = tk.Frame(parent, bg=deep_color, relief=tk.RAISED, borderwidth=2)
        card.grid(row=row, column=col, padx=5, pady=5, sticky='nsew')
        parent.columnconfigure(col, weight=1)
        
        tk.Label(card, text=title, font=('微软雅黑', 10), bg=deep_color, fg='white').pack(pady=(10, 5))
        tk.Label(card, text=str(value), font=('Arial', 20, 'bold'), bg=deep_color, fg='white').pack(pady=(0, 10))
    
    def _show_daily_analysis(self):
        """显示每日分析（图形化界面）"""
        analysis_window = tk.Toplevel(self.root)
        analysis_window.title("每日分析")
        analysis_window.geometry("850x750")
        analysis_window.configure(bg='#F5F5F5')
        
        # 设置窗口图标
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
        
        title_label = tk.Label(title_frame, text="📈 每日分析", font=('微软雅黑', 16, 'bold'),
                              bg='#FF9800', fg='white')
        title_label.pack(side=tk.LEFT, padx=20, pady=10)
        
        # 控制栏
        control_frame = tk.Frame(analysis_window, bg='#F5F5F5')
        control_frame.pack(fill=tk.X, padx=15, pady=8)
        
        tk.Label(control_frame, text="选择日期:", font=('微软雅黑', 10),
                bg='#F5F5F5').pack(side=tk.LEFT, padx=5)
        
        from datetime import timedelta
        date_list = [(datetime.now() - timedelta(days=i)).strftime('%Y-%m-%d') for i in range(30)]
        
        date_var = tk.StringVar(value=datetime.now().strftime('%Y-%m-%d'))
        date_combo = ttk.Combobox(control_frame, textvariable=date_var, values=date_list,
                                   font=('Arial', 10), width=12, state='readonly')
        date_combo.pack(side=tk.LEFT, padx=5)
        
        # 主内容区域
        content_frame = tk.Frame(analysis_window, bg='#F5F5F5')
        content_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=(0, 15))
        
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
        """显示分析内容（图形化，优化布局）"""
        # 清空现有内容
        for widget in parent.winfo_children():
            widget.destroy()
        
        # 基本统计 - 直接放在 parent 中
        basic = analysis['basic_stats']
        stats_frame = tk.LabelFrame(parent, text=f"📊 {analysis['date']} 基本统计",
                                    font=('微软雅黑', 11, 'bold'), bg='#F5F5F5',
                                    relief=tk.GROOVE, borderwidth=2)
        stats_frame.pack(fill=tk.X, padx=10, pady=(5, 8))
        
        cards = tk.Frame(stats_frame, bg='#F5F5F5')
        cards.pack(fill=tk.X, padx=8, pady=8)
        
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
                tk.Label(item_frame, text=f"{hour}:00 - {int(hour)+1}:00",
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
                
                tree.insert('', 'end', values=(f"{hour}:00 - {int(hour)+1}:00", total_h, nsfw_h, safe_h))
            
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
        tk.Label(frame1, text="(值越大越不敏感，建议 0.5-0.7)", font=('微软雅黑', 9), fg='gray', bg='#F5F5F5').pack(anchor=tk.W)
        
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
        tk.Label(frame3, text="(避免频繁弹窗，建议 30-120 秒)", font=('微软雅黑', 9), fg='gray', bg='#F5F5F5').pack(anchor=tk.W)
        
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
        tk.Label(frame5, text="(开启后程序启动即开始监控)", font=('微软雅黑', 9), fg='gray', bg='#F5F5F5').pack(anchor=tk.W)
        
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
                messagebox.showinfo("成功", f"设置已保存\n\n敏感度: {sensitivity_var.get():.2f}\n检测间隔: {interval_var.get()}秒\n色图提示: {popup_status}")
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
        self.last_nsfw_score = nsfw_score
        self.last_safe_score = safe_score
        
        if is_nsfw:
            self.current_status = "danger"
            self.status_canvas.itemconfig(self.status_circle, fill='#F44336', outline='#C62828')
            self.status_canvas.itemconfig(self.status_text, text="🔥 色图")
            self.nsfw_score_label.config(fg='#C62828')
            # 闪烁效果
            self.root.after(500, lambda: self.status_canvas.itemconfig(self.status_circle, fill='#EF5350'))
            self.root.after(1000, lambda: self.status_canvas.itemconfig(self.status_circle, fill='#F44336'))
        else:
            self.current_status = "safe"
            self.status_canvas.itemconfig(self.status_circle, fill='#4CAF50', outline='#2E7D32')
            self.status_canvas.itemconfig(self.status_text, text="😴 健康")
            self.nsfw_score_label.config(fg='#388E3C')
        
        # 显示分数和百分比
        nsfw_percent = nsfw_score * 100
        safe_percent = safe_score * 100
        
        self.nsfw_score_label.config(text=f"{nsfw_score:.4f} ({nsfw_percent:.1f}%)")
        self.safe_score_label.config(text=f"{safe_score:.4f} ({safe_percent:.1f}%)")
        self.last_check_label.config(text=datetime.now().strftime('%H:%M:%S'))
    
    def _update_loop(self):
        """更新循环"""
        while self.running:
            try:
                # 更新统计信息（每次都更新）
                stats = self.db.get_total_statistics()
                current_total = stats['total_detections']
                
                self.stat_labels['total'].config(text=str(current_total))
                self.stat_labels['danger'].config(text=str(stats['nsfw_detections']))
                self.stat_labels['safe'].config(text=str(stats['safe_detections']))
                self.stat_labels['today'].config(text=str(stats['today_total']))
                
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
            
            if os.path.exists(icon_path):
                # 从 .ico 文件加载图标
                icon_image = Image.open(icon_path)
                print(f"已加载托盘图标: {icon_path}")
            else:
                # 如果找不到图标文件，创建一个简单的默认图标
                print(f"图标文件不存在: {icon_path}，使用默认图标")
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
    
    def run(self):
        """运行 GUI"""
        self.root.mainloop()
