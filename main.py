#!/usr/bin/env python
# -*- coding: utf-8 -*-
 
 
import os
os.environ['TF_ENABLE_ONEDNN_OPTS'] = '0'
import sys
import time
import threading
import ctypes
from concurrent.futures import ThreadPoolExecutor, as_completed
from PIL import ImageGrab, Image, ImageDraw
import pystray
from pystray import MenuItem as item
 
 
# 延迟导入 Transformers 和 Torch，加快启动速度
# 这些库会在 NSFWDetector 初始化时按需导入
 
class Config:
    """配置类（已废弃，使用 ConfigManager）"""
    def __init__(self):
        # 为了兼容性保留，实际使用 ConfigManager
        from config_manager import ConfigManager
        self.manager = ConfigManager()
        
        # 从配置管理器加载配置
        self.sensitivity = self.manager.get('sensitivity', 0.6)
        self.check_interval = self.manager.get('check_interval', 3)
        self.monitor_mode = self.manager.get('monitor_mode', 'full_screen')
        self.alert_text = self.manager.get('alert_text', "检测到不适宜内容！")
        self.start_on_launch = self.manager.get('start_on_launch', False)
        self.log_file = "log.txt"
        self.hide_console_on_start = self.manager.get('hide_console_on_start', True)
        self.alert_cooldown = self.manager.get('alert_cooldown', 60)
        self.enable_popup = self.manager.get('enable_popup', False)  # 默认不弹窗
        self.share_reminder_threshold = self.manager.get('share_reminder_threshold', 0.8)
    
    def save(self):
        """保存配置"""
        self.manager.set('sensitivity', self.sensitivity)
        self.manager.set('check_interval', self.check_interval)
        self.manager.set('monitor_mode', self.monitor_mode)
        self.manager.set('alert_text', self.alert_text)
        self.manager.set('start_on_launch', self.start_on_launch)
        self.manager.set('hide_console_on_start', self.hide_console_on_start)
        self.manager.set('alert_cooldown', self.alert_cooldown)
        self.manager.set('enable_popup', self.enable_popup)
        self.manager.set('share_reminder_threshold', self.share_reminder_threshold)
 
class NSFWDetector:
    """NSFW检测器 - 使用 Hugging Face Transformers 模型"""
    def __init__(self, model_path=None, splash=None):
        print("初始化NSFW检测器...")
        self.detector = None
        self.transformers_available = None  # 延迟检查
        self.torch_available = None  # 延迟检查
        self.model_loaded = False
        self.splash = splash  # 保存splash引用用于显示下载进度
        
        # 不在初始化时加载模型，等到第一次检测时再加载
        print("✓ 检测器已就绪（模型将在首次检测时加载）")
     
    def check_model_exists(self):
        """检查模型是否已下载"""
        script_dir = os.path.dirname(os.path.abspath(__file__))
        model_cache_dir = os.path.join(script_dir, "models")
        model_local_path = os.path.join(model_cache_dir, "models--Falconsai--nsfw_image_detection")
        return os.path.exists(model_local_path)
    
    def initialize_detector(self):
        """初始化 Hugging Face Transformers NSFW 模型（在后台线程中）"""
        try:
            print("正在加载 NSFW 检测模型...")
            print("模型: Falconsai/nsfw_image_detection")
            
            from transformers import pipeline
            import os
            
            # 设置模型缓存目录为项目的 models 文件夹
            script_dir = os.path.dirname(os.path.abspath(__file__))
            model_cache_dir = os.path.join(script_dir, "models")
            os.makedirs(model_cache_dir, exist_ok=True)
            
            print(f"模型缓存目录: {model_cache_dir}")
            
            # 检查本地是否已有模型
            model_exists = self.check_model_exists()
            
            if model_exists:
                print("✓ 发现本地缓存模型，直接加载...")
                if self.splash:
                    self.splash.update_status("正在加载模型...", "从本地缓存加载")
            else:
                print("首次运行会自动下载模型（约343MB），请稍候...")
                if self.splash:
                    self.splash.update_status("正在下载模型...", "首次运行需要下载约343MB，请耐心等待")
                    self.splash.set_indeterminate()
            
            # 加载模型（使用CPU，显存占用低）
            # device=-1 表示使用CPU，如果要用GPU可以设为0
            # cache_dir 指定模型缓存到项目目录
            # framework="pt" 强制使用 PyTorch，避免 TensorFlow 依赖
            import torch
            
            # 如果需要下载，显示进度
            progress_thread = None
            if not model_exists and self.splash:
                # 启动一个线程来更新进度（模拟，因为transformers不提供实时进度）
                import threading
                progress_thread = threading.Thread(target=self._simulate_download_progress, daemon=False)
                progress_thread.start()
            
            # 加载模型（这个过程会阻塞，直到下载和加载完成）
            # 注意：这里会阻塞，但因为是在后台线程中，不会影响 splash 界面
            self.detector = pipeline(
                "image-classification",
                model="Falconsai/nsfw_image_detection",
                device=-1,  # 使用CPU
                framework="pt",  # 强制使用 PyTorch
                trust_remote_code=True,
                model_kwargs={
                    "cache_dir": model_cache_dir,
                    "dtype": torch.float32,  # 使用 dtype 而不是 torch_dtype
                    "low_cpu_mem_usage": True  # 低内存模式
                }
            )
            
            # 等待进度线程结束
            if progress_thread and progress_thread.is_alive():
                progress_thread.join(timeout=2)
            
            if self.splash:
                self.splash.update_progress(100)
                self.splash.update_status("模型加载完成", "准备就绪")
                import time
                time.sleep(0.5)
                self.splash.set_indeterminate()
            
            print("✓ NSFW 模型加载成功")
            print("  - 模型: Falconsai/nsfw_image_detection")
            print("  - 模型大小: ~343MB")
            print("  - 运行设备: CPU")
            print("  - 预计推理时间: ~300-500ms/图")
            print("  - 分类: drawings, hentai, neutral, porn, sexy")
            print(f"  - 模型位置: {model_cache_dir}")
            
        except Exception as e:
            print(f"NSFW 模型加载失败: {e}")
            import traceback
            traceback.print_exc()
            self.detector = None
    
    def _simulate_download_progress(self):
        """模拟下载进度（因为transformers不提供实时进度回调）"""
        if not self.splash:
            return
        
        import time
        # 模拟下载进度，更慢更真实（343MB 大约需要 2-5 分钟）
        for i in range(0, 101, 1):  # 改为1，更细腻的进度
            if self.check_model_exists() and i > 95:
                # 模型已下载完成，且进度接近100%
                self.splash.update_progress(100)
                self.splash.update_status("下载完成", "正在加载模型...")
                break
            time.sleep(1.5)  # 更慢的更新速度，更真实
            try:
                self.splash.update_progress(i)
                if i < 20:
                    self.splash.update_status("正在下载模型...", f"下载中 {i}% - 约需 2-5 分钟，请耐心等待")
                elif i < 50:
                    self.splash.update_status("正在下载模型...", f"下载中 {i}% - 正在下载中...")
                elif i < 80:
                    self.splash.update_status("正在下载模型...", f"下载中 {i}% - 即将完成")
                else:
                    self.splash.update_status("正在下载模型...", f"下载中 {i}% - 最后阶段")
            except:
                break
 
     
    def capture_screen(self):
        """捕获整个屏幕"""
        try:
            print("正在捕获屏幕...")
            image = ImageGrab.grab()
            print(f"成功捕获屏幕，尺寸: {image.size}")
            return image
        except Exception as e:
            print(f"屏幕捕获失败: {e}")
            return None
     
    def capture_active_window(self):
        """捕获活动窗口（真正的窗口区域）"""
        try:
            print("正在捕获活动窗口...")
            
            # 获取前台窗口句柄
            hwnd = ctypes.windll.user32.GetForegroundWindow()
            
            if hwnd == 0:
                print("无法获取活动窗口，回退到全屏捕获")
                return ImageGrab.grab()
            
            # 获取窗口矩形区域
            rect = ctypes.wintypes.RECT()
            ctypes.windll.user32.GetWindowRect(hwnd, ctypes.pointer(rect))
            
            left, top, right, bottom = rect.left, rect.top, rect.right, rect.bottom
            width = right - left
            height = bottom - top
            
            # 检查窗口是否有效
            if width <= 0 or height <= 0 or width > 10000 or height > 10000:
                print(f"窗口尺寸异常 ({width}x{height})，回退到全屏捕获")
                return ImageGrab.grab()
            
            # 捕获窗口区域
            print(f"活动窗口位置: ({left}, {top}, {right}, {bottom})")
            image = ImageGrab.grab(bbox=(left, top, right, bottom))
            print(f"成功捕获活动窗口，尺寸: {image.size}")
            return image
            
        except Exception as e:
            print(f"活动窗口捕获失败: {e}，回退到全屏捕获")
            return ImageGrab.grab()
     
    def detect_nsfw(self, image):
        """执行NSFW检测 - 返回0~1之间的置信度"""
        print("执行NSFW检测...")
         
        if not image:
            print("没有图像可检测")
            return None
        
        # 首次检测时加载模型
        if not self.model_loaded:
            print("首次检测，正在加载模型...")
            
            # 检查依赖
            if self.transformers_available is None:
                try:
                    from transformers import pipeline
                    self.transformers_available = True
                    print("✓ Transformers 可用")
                except:
                    self.transformers_available = False
                    print("✗ Transformers 不可用")
            
            if self.torch_available is None:
                try:
                    import torch
                    self.torch_available = True
                    print(f"✓ PyTorch 可用 (版本 {torch.__version__})")
                except:
                    self.torch_available = False
                    print("✗ PyTorch 不可用")
            
            if not self.transformers_available or not self.torch_available:
                print("✗ 缺少必要依赖，无法执行NSFW检测")
                return {
                    'safe': 0.0,
                    'nsfw': 0.0,
                    'details': {"error": "缺少 Transformers 或 PyTorch 依赖"}
                }
            
            # 加载模型（会自动显示下载进度如果需要）
            self.initialize_detector()
            self.model_loaded = True
         
        if not self.detector:
            print("✗ 模型加载失败")
            return {
                'safe': 0.0,
                'nsfw': 0.0,
                'details': {"error": "无法初始化NSFW模型"}
            }
         
        try:
            print("使用 Transformers 模型进行检测...")
            start_time = time.time()
            
            width, height = image.size
            print(f"原始图像尺寸: {width}x{height}")
            
            # 优化预处理：保留更多细节，不过度缩小
            # 新策略：只在图像非常大时才缩小，且保留更高分辨率
            min_target = 600   # 最小尺寸（放大阈值）
            max_target = 2048  # 最大尺寸（缩小阈值，从1200提高到2048）
            
            min_dim = min(width, height)
            max_dim = max(width, height)
            
            # 如果图像太小，放大到至少 600px
            if min_dim < min_target:
                scale = min_target / min_dim
                new_width = int(width * scale)
                new_height = int(height * scale)
                print(f"图像较小，放大到 {new_width}x{new_height} 以提高检测精度...")
                image = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
            # 只在图像非常大时才缩小（超过2048px）
            elif max_dim > max_target:
                scale = max_target / max_dim
                new_width = int(width * scale)
                new_height = int(height * scale)
                print(f"图像过大，缩小到 {new_width}x{new_height}...")
                image = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
            else:
                print(f"图像尺寸适中 ({width}x{height})，保持原样检测...")
            
            # 使用预处理后的图像进行检测
            result = self.detector(image)
            
            end_time = time.time()
            print(f"检测完成，耗时: {end_time - start_time:.2f}秒")
            print(f"检测结果: {result}")
             
            # 提取 NSFW 置信度
            # 支持多种模型输出格式
            nsfw_score = 0.0
            safe_score = 0.0
            detailed_info = {}
            
            for item in result:
                label = item['label'].lower()
                score = float(item['score'])
                detailed_info[label] = score
                
                # NSFW 相关标签（支持多种模型）
                if any(keyword in label for keyword in ['nsfw', 'porn', 'hentai', 'sexy', 'explicit']):
                    nsfw_score += score
                # 安全相关标签
                elif any(keyword in label for keyword in ['normal', 'safe', 'sfw', 'neutral', 'drawings']):
                    safe_score += score
             
            print(f"详细分类: {detailed_info}")
            print(f"NSFW 总分: {nsfw_score:.3f}")
            print(f"安全总分: {safe_score:.3f}")
             
            return {
                'safe': safe_score,
                'nsfw': nsfw_score,
                'details': detailed_info
            }
             
        except Exception as e:
            print(f"检测过程中出错: {e}")
            import traceback
            traceback.print_exc()
            return {
                'safe': 0.0,
                'nsfw': 0.0,
                'details': {"error": f"检测过程出错: {str(e)}"}
            }
     
    def __del__(self):
        """清理模型资源"""
        try:
            if hasattr(self, 'detector') and self.detector:
                print("清理NSFW模型资源...")
                self.detector = None
        except Exception as e:
            print(f"清理资源时出错: {e}")
 
class NSFWMonitorApp:
    """NSFW Content Engagement Tracker 应用"""
    def __init__(self, use_gui=False, splash=None):
        print("初始化 NSFW Content Engagement Tracker...")
        
        # 保存 splash 引用
        self.splash = splash
        
        # 更新加载状态
        if splash:
            splash.update_status("正在加载配置...", "读取设置文件")
        
        self.config = Config()
        
        if splash:
            splash.update_status("正在初始化检测器...", "准备 AI 模型")
        
        self.detector = NSFWDetector(splash=splash)
        self.running = False
        self.thread = None
        self.icon = None
        self.console_visible = True
        self.use_gui = use_gui
        self.gui = None
        self.last_alert_time = 0
        self.last_share_check_time = 0
        self.model_loader = None  # 异步模型加载器
        
        # 初始化数据库
        if use_gui:
            if splash:
                splash.update_status("正在初始化数据库...", "创建数据表")
            
            try:
                from nsfw_db import NSFWDatabase
                self.db = NSFWDatabase()
                print("数据库初始化成功")
            except Exception as e:
                print(f"数据库初始化失败: {e}")
                self.db = None
        else:
            self.db = None
        
        # 不在这里预加载模型，由 startup_manager 统一管理
        # 这样可以更好地控制启动流程和进度显示
        
        print(f"配置已设置: 敏感度={self.config.sensitivity}, 检测间隔={self.config.check_interval}秒, 监控模式={self.config.monitor_mode}")
        self.log_message("应用初始化完成")
    
    def _preload_model(self):
        """预加载模型（使用异步加载器，非阻塞）"""
        try:
            print("预加载 AI 模型...")
            
            # 使用异步加载器
            from async_model_loader import AsyncModelLoader
            
            self.model_loader = AsyncModelLoader(splash=self.splash)
            load_thread = self.model_loader.load_model_async(self.detector)
            
            # 不在这里等待，让加载在后台进行
            # 模型会在后台加载，首次检测时如果还没加载完会等待
            print("✓ 模型开始在后台加载...")
            
        except Exception as e:
            print(f"模型预加载失败: {e}")
            import traceback
            traceback.print_exc()
     
    def hide_console(self):
        """隐藏控制台窗口"""
        try:
            # 使用Windows API显示弹窗提示
            title = "NSFW Content Engagement Tracker"
            message = "我将在后台保护你的安全！你可随时在任务栏右下角找到我！"
            # MB_OK - 只有确定按钮, MB_ICONINFORMATION - 信息图标
            MB_OK = 0x00000000
            MB_ICONINFORMATION = 0x00000040
            ctypes.windll.user32.MessageBoxW(None, message, title, MB_OK | MB_ICONINFORMATION)
             
            # 获取当前进程的控制台窗口句柄
            hwnd = ctypes.windll.kernel32.GetConsoleWindow()
            if hwnd != 0:
                # 隐藏窗口
                ctypes.windll.user32.ShowWindow(hwnd, 0)  # 0 = SW_HIDE
                self.console_visible = False
        except Exception as e:
            print(f"隐藏控制台窗口失败: {e}")
     
    def show_console(self):
        """显示控制台窗口"""
        try:
            # 获取当前进程的控制台窗口句柄
            hwnd = ctypes.windll.kernel32.GetConsoleWindow()
            if hwnd != 0:
                # 显示窗口
                ctypes.windll.user32.ShowWindow(hwnd, 1)  # 1 = SW_SHOWNORMAL
                # 将窗口设置为前台窗口
                ctypes.windll.user32.SetForegroundWindow(hwnd)
                self.console_visible = True
                print("控制台窗口已显示")
        except Exception as e:
            print(f"显示控制台窗口失败: {e}")
     
    def toggle_console_visibility(self):
        """切换控制台窗口可见性"""
        if self.console_visible:
            self.hide_console()
        else:
            self.show_console()
     
    def log_message(self, message):
        """写入日志到文件（精简版，只保存重要信息）"""
        # 只记录重要信息，减少日志量
        important_keywords = ['初始化', '启动', '停止', '失败', '错误', '警告', '色图', '分享']
        if not any(keyword in message for keyword in important_keywords):
            return  # 跳过不重要的日志
        
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
        log_entry = f"[{timestamp}] {message}\n"
         
        # 写入到日志文件
        try:
            log_file_path = os.path.join(os.getcwd(), self.config.log_file)
            
            # 清理3天前的日志
            self._clean_old_logs(log_file_path)
            
            with open(log_file_path, "a", encoding="utf-8") as f:
                f.write(log_entry)
        except Exception as e:
            print(f"写入日志失败: {e}")
    
    def _clean_old_logs(self, log_file_path):
        """清理3天前的日志"""
        try:
            if not os.path.exists(log_file_path):
                return
            
            # 读取现有日志
            with open(log_file_path, "r", encoding="utf-8") as f:
                lines = f.readlines()
            
            # 只保留最近3天的日志
            from datetime import datetime, timedelta
            cutoff_date = datetime.now() - timedelta(days=3)
            
            new_lines = []
            for line in lines:
                try:
                    # 提取日期
                    if line.startswith('['):
                        date_str = line[1:20]  # [YYYY-MM-DD HH:MM:SS]
                        log_date = datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S")
                        if log_date >= cutoff_date:
                            new_lines.append(line)
                except:
                    new_lines.append(line)  # 保留无法解析的行
            
            # 如果日志被清理了，重写文件
            if len(new_lines) < len(lines):
                with open(log_file_path, "w", encoding="utf-8") as f:
                    f.writelines(new_lines)
                print(f"已清理 {len(lines) - len(new_lines)} 条旧日志")
        except Exception as e:
            print(f"清理日志失败: {e}")
             
    def show_alert(self):
        """显示警告对话框"""
        self.log_message("显示警告对话框: " + self.config.alert_text)
        try:
            # 使用Windows API显示悬浮窗置顶的警告对话框
            # 参数解释：
            # 0 - 父窗口句柄
            # self.config.alert_text - 消息文本
            # "NSFW内容检测警告" - 标题
            # 组合标志:
            # 0x40 (MB_ICONINFORMATION) - 信息图标
            # 0x1 (MB_OK) - 确定按钮
            # 0x00000004 (MB_SYSTEMMODAL) - 系统模态（置顶）
            # 0x00000010 (MB_SETFOREGROUND) - 设置为前台窗口
            # 0x00000080 (MB_TOPMOST) - 始终在顶部
            result = ctypes.windll.user32.MessageBoxW(
                0, 
                self.config.alert_text, 
                "NSFW内容检测警告", 
                0x40 | 0x1 | 0x00000004 | 0x00000010 | 0x00000080
            )
            self.log_message(f"警告对话框已显示并关闭，用户点击结果: {result}")
        except Exception as e:
            self.log_message(f"显示Windows消息框失败: {e}")
     
    def create_image(self):
        """创建托盘图标"""
        try:
            image = Image.new('RGB', (64, 64), color='red')
            draw = ImageDraw.Draw(image)
            draw.text((10, 25), "NSFW", fill='white')
            print("已创建托盘图标")
            return image
        except Exception as e:
            print(f"创建图标失败: {e}")
            # 返回一个简单的默认图像
            return Image.new('RGB', (64, 64), color='red')
     
    def start_monitoring(self):
        """开始监控"""
        if not self.running:
            print("开始监控...")
            self.running = True
            self.thread = threading.Thread(target=self.monitor_loop)
            self.thread.daemon = True
            self.thread.start()
            print("监控已启动")
     
    def stop_monitoring(self):
        """停止监控"""
        if self.running:
            print("停止监控...")
            self.running = False
            if self.thread:
                self.thread.join(timeout=5)
            print("监控已停止")
     
    def monitor_loop(self):
        """监控循环 - 优化版本，增强异常处理和退出响应"""
        print("进入监控循环...")
         
        # 确保running标志初始为True
        while self.running:
            try:
                # 先检查running状态，避免在长时间操作前不检查
                if not self.running:
                    break
                 
                # 截图 - 加入超时或分段处理
                try:
                    print(f"当前监控模式: {self.config.monitor_mode}")
                    if self.config.monitor_mode == 'active_window':
                        image = self.detector.capture_active_window()
                    elif self.config.monitor_mode == 'hybrid':
                        # 混合模式：同时检测活动窗口和全屏，活动窗口权重更高
                        print("启用混合检测模式...")
                        image = None  # 将在检测阶段处理
                    else:
                        image = self.detector.capture_screen()
                except Exception as capture_error:
                    print(f"屏幕捕获异常: {capture_error}")
                    self.log_message(f"屏幕捕获异常: {capture_error}")
                    # 短暂暂停后继续，不立即退出循环
                    time.sleep(1)
                    continue
                 
                # 再次检查running状态
                if not self.running:
                    break
                 
                # 检测 - 加入异常处理
                try:
                    if self.config.monitor_mode == 'hybrid':
                        # 混合模式：分别检测活动窗口和全屏
                        print("=== 混合检测模式 ===")
                        
                        # 1. 检测活动窗口（权重 70%）
                        active_window = self.detector.capture_active_window()
                        result_active = self.detector.detect_nsfw(active_window) if active_window else None
                        
                        # 2. 检测全屏（权重 30%）
                        full_screen = self.detector.capture_screen()
                        result_full = self.detector.detect_nsfw(full_screen) if full_screen else None
                        
                        # 3. 加权合并结果
                        if result_active and result_full:
                            nsfw_active = result_active.get('nsfw', 0.0)
                            nsfw_full = result_full.get('nsfw', 0.0)
                            
                            # 活动窗口权重 70%，全屏权重 30%
                            nsfw_weighted = nsfw_active * 0.7 + nsfw_full * 0.3
                            safe_weighted = result_active.get('safe', 0.0) * 0.7 + result_full.get('safe', 0.0) * 0.3
                            
                            print(f"活动窗口 NSFW: {nsfw_active:.3f} | 全屏 NSFW: {nsfw_full:.3f}")
                            print(f"加权结果 NSFW: {nsfw_weighted:.3f} (活动窗口70% + 全屏30%)")
                            
                            result = {
                                'nsfw': nsfw_weighted,
                                'safe': safe_weighted,
                                'details': {
                                    'active_window': result_active.get('details', {}),
                                    'full_screen': result_full.get('details', {}),
                                    'weighted_nsfw': nsfw_weighted
                                }
                            }
                        else:
                            result = result_active or result_full
                    else:
                        # 普通模式
                        result = self.detector.detect_nsfw(image)
                except Exception as detect_error:
                    print(f"NSFW检测异常: {detect_error}")
                    self.log_message(f"NSFW检测异常: {detect_error}")
                    result = None
                 
                # 再次检查running状态
                if not self.running:
                    break
                 
                # 将检测结果写入日志 - 安全处理确保不崩溃
                if result:
                    try:
                        # 安全地获取检测结果，使用get方法避免KeyError
                        nsfw_score = result.get('nsfw', 0.0)
                        safe_score = result.get('safe', 0.0)
                        details = result.get('details', {})
                         
                        # 构建详细的日志内容
                        log_content = f"检测结果 - NSFW总分: {nsfw_score:.4f}, 安全内容总分: {safe_score:.4f}\n详情: "
                         
                        # 格式化详细信息
                        if isinstance(details, dict):
                            category_details = []
                            # 优先显示NSFW类别
                            for cat in ['porn', 'hentai', 'sexy']:
                                if cat in details:
                                    category_details.append(f"{cat}: {details[cat]:.4f}")
                            # 然后显示安全类别
                            for cat in ['neutral', 'drawing']:
                                if cat in details:
                                    category_details.append(f"{cat}: {details[cat]:.4f}")
                             
                            log_content += " | ".join(category_details)
                        else:
                            log_content += str(details)
                         
                        self.log_message(log_content)
                    except Exception as log_error:
                        print(f"日志记录异常: {log_error}")
                        self.log_message(f"日志记录异常: {log_error}")
                else:
                    print("检测失败，没有结果返回")
                    self.log_message("检测失败，没有结果返回")
                 
                # 判断是否超过阈值并显示警告 - 增强鲁棒性
                try:
                    nsfw_score = result.get('nsfw', 0.0) if result and isinstance(result, dict) else 0.0
                    safe_score = result.get('safe', 0.0) if result and isinstance(result, dict) else 0.0
                    is_nsfw = nsfw_score > self.config.sensitivity
                    
                    # 保存到数据库
                    if self.db:
                        try:
                            details = result.get('details', {}) if result and isinstance(result, dict) else {}
                            self.db.add_detection_record(nsfw_score, safe_score, 1 if is_nsfw else 0, details)
                        except Exception as db_error:
                            print(f"数据库记录失败: {db_error}")
                    
                    # 更新 GUI
                    if self.gui:
                        try:
                            self.gui.update_status(nsfw_score, safe_score, is_nsfw)
                        except Exception as gui_error:
                            print(f"GUI 更新失败: {gui_error}")
                    
                    # 检查是否需要分享提醒（非健康指数超过80%）
                    current_time = time.time()
                    if current_time - self.last_share_check_time >= 300:  # 每5分钟检查一次
                        self.last_share_check_time = current_time
                        self._check_share_reminder()
                    
                    if is_nsfw:
                        # 增加戒色追踪器的 NSFW 计数
                        if self.gui and hasattr(self.gui, 'abstinence'):
                            try:
                                self.gui.abstinence.increment_nsfw_count()
                                print("已记录到戒色追踪器")
                            except Exception as abs_error:
                                print(f"戒色追踪器更新失败: {abs_error}")
                        
                        current_time = time.time()
                        time_since_last_alert = current_time - self.last_alert_time
                        
                        print(f"⚠ 检测到不适宜内容！NSFW分数: {nsfw_score:.4f} (阈值: {self.config.sensitivity})")
                        print(f"   详细分数 - NSFW: {nsfw_score:.4f}, SFW: {safe_score:.4f}")
                        self.log_message(f"检测到不适宜内容 - NSFW分数: {nsfw_score:.4f}")
                        
                        # 检查是否启用弹窗
                        if self.config.enable_popup:
                            # 检查是否在冷却时间内
                            if time_since_last_alert >= self.config.alert_cooldown:
                                print(f"显示警告弹窗（距上次弹窗 {time_since_last_alert:.0f} 秒）")
                                self.last_alert_time = current_time
                                # 在独立线程中显示警告，避免阻塞监控循环
                                threading.Thread(target=self.show_alert, daemon=True).start()
                            else:
                                remaining = self.config.alert_cooldown - time_since_last_alert
                                print(f"警告已记录，但在冷却时间内不弹窗（还需等待 {remaining:.0f} 秒）")
                        else:
                            print("弹窗已禁用，仅记录警告")
                    else:
                        print(f"✓ 内容安全 - NSFW: {nsfw_score:.4f}, SFW: {safe_score:.4f} (阈值: {self.config.sensitivity})")
                except Exception as alert_error:
                    print(f"警告显示异常: {alert_error}")
                    self.log_message(f"警告显示异常: {alert_error}")
                     
            except Exception as e:
                print(f"监控循环异常: {e}")
                self.log_message(f"监控循环异常: {e}")
                # 简化异常处理，避免在循环中过度复杂
                import traceback
                traceback.print_exc()
                # 确保异常不会导致监控循环终止
                time.sleep(1)
                continue
             
            # 等待下一次检测 - 使用中断检测的方式，允许更快响应退出请求
            try:
                wait_start = time.time()
                wait_time = self.config.check_interval
                # 在等待期间定期检查running标志
                while self.running and (time.time() - wait_start) < wait_time:
                    time.sleep(0.5)  # 小时间间隔检查，既能响应退出，又不会过度消耗CPU
                     
                if not self.running:
                    print("检测到退出信号，监控循环即将结束...")
            except Exception as e:
                print(f"等待过程中出错: {e}")
                self.log_message(f"等待过程中出错: {e}")
                # 确保等待出错也不会终止循环
                pass
         
        print("监控循环已结束")
     
    def show_alert(self):
        """显示警告对话框"""
        print("开始显示警告对话框...")
        try:
            # 定义窗口样式标志，增强置顶效果
            # MB_ICONEXCLAMATION = 0x30 - 警告图标
            # MB_OK = 0x0 - 确定按钮
            # MB_TOPMOST = 0x00040000 - 总是置顶
            # MB_SYSTEMMODAL = 0x00001000 - 系统模态对话框
            # MB_SETFOREGROUND = 0x00010000 - 强制设置为前景窗口
            # MB_TASKMODAL = 0x00000020 - 任务模态对话框
            MB_FLAGS = 0x30 | 0x0 | 0x00040000 | 0x00001000 | 0x00010000 | 0x00000020
             
            # 获取当前活动窗口作为父窗口
            hwnd = ctypes.windll.user32.GetForegroundWindow()
             
            # 使用Windows API显示高优先级警告对话框
            result = ctypes.windll.user32.MessageBoxW(
                hwnd,  # 使用当前活动窗口作为父窗口
                self.config.alert_text, 
                "⚠️ NSFW内容检测警告 ⚠️",  # 添加警告符号
                MB_FLAGS
            )
            print(f"警告对话框已显示并关闭，用户点击结果: {result}")
        except Exception as e:
            print(f"显示Windows消息框失败: {e}")
    
    def _check_share_reminder(self):
        """检查是否需要显示分享提醒"""
        try:
            if not self.db:
                return
            
            # 获取今日统计
            stats = self.db.get_total_statistics()
            today_total = stats.get('today_total', 0)
            today_nsfw = stats.get('today_nsfw', 0)
            
            if today_total == 0:
                return
            
            # 计算非健康指数
            unhealthy_rate = today_nsfw / today_total
            
            # 如果非健康指数超过80%，且今天还没提醒过
            if unhealthy_rate >= self.config.share_reminder_threshold:
                if self.config.manager.should_show_share_reminder():
                    print(f"🔥 非健康指数达到 {unhealthy_rate*100:.1f}%，显示分享提醒")
                    self._show_share_reminder(unhealthy_rate)
                    self.config.manager.mark_share_reminder_shown()
        except Exception as e:
            print(f"检查分享提醒失败: {e}")
    
    def _show_share_reminder(self, rate):
        """显示分享提醒"""
        try:
            MB_FLAGS = 0x40 | 0x0 | 0x00040000 | 0x00001000 | 0x00010000
            hwnd = ctypes.windll.user32.GetForegroundWindow()
            
            message = f"🔥 今日非健康指数已达 {rate*100:.1f}%！\n\n好东西要记得分享给群友一起观看哦！😏"
            
            ctypes.windll.user32.MessageBoxW(
                hwnd,
                message,
                "🎉 分享提醒",
                MB_FLAGS
            )
            print("分享提醒已显示")
        except Exception as e:
            print(f"显示分享提醒失败: {e}")
     
    def create_menu(self):
        """创建托盘菜单"""
        return pystray.Menu(
            item('开始监控', self.start_monitoring, enabled=lambda icon_item: not self.running),
            item('停止监控', self.stop_monitoring, enabled=lambda icon_item: self.running),
            item('---', lambda: None),  # 分隔符
            item('显示控制台', self.show_console, enabled=lambda icon_item: not self.console_visible),
            item('隐藏控制台', self.hide_console, enabled=lambda icon_item: self.console_visible),
            item('显示测试警告', self.show_alert),
            item('退出', self.exit_program)
        )
     
    def exit_program(self):
        """退出程序，确保正确清理所有资源"""
        print("正在退出程序...")
        # 设置运行标志为False，让监控线程自然退出
        self.running = False
        # 停止监控并等待线程结束
        self.stop_monitoring()
        # 停止图标事件循环
        if self.icon:
            try:
                self.icon.stop()
                print("托盘图标事件循环已停止")
            except Exception as e:
                print(f"停止托盘图标时出错: {e}")
        # 尝试清理检测器资源
        if hasattr(self, 'detector'):
            try:
                if hasattr(self.detector, '__del__'):
                    self.detector.__del__()
                print("检测器资源已清理")
            except Exception as e:
                print(f"清理检测器资源时出错: {e}")
        print("程序已退出")
        # 在直接运行时，确保程序能够真正退出
        if __name__ == '__main__':
            sys.exit(0)
     
    def run(self):
        """运行应用"""
        print("启动 NSFW Content Engagement Tracker（真实模型版本）...")
        
        # 如果使用 GUI 模式
        if self.use_gui:
            print("启动 GUI 模式...")
            try:
                from gui_app import NSFWMonitorGUI
                
                # 定义关闭 splash 的函数
                def close_splash_when_ready():
                    """等待模型加载完成后关闭 splash"""
                    if self.model_loader and not self.model_loader.loaded:
                        # 模型还在加载，100ms 后再检查
                        if self.splash and hasattr(self.splash, 'root'):
                            self.splash.root.after(100, close_splash_when_ready)
                    else:
                        # 模型加载完成或没有使用异步加载器
                        if self.splash:
                            if self.model_loader and self.model_loader.loaded:
                                self.detector.model_loaded = True
                                self.detector.transformers_available = True
                                self.detector.torch_available = True
                            
                            self.splash.update_status("启动完成", "准备就绪")
                            import time
                            time.sleep(0.3)
                            self.splash.close()
                            self.splash = None
                
                # 更新 splash 状态
                if self.splash:
                    self.splash.update_status("正在创建界面...", "初始化 GUI 组件")
                
                self.gui = NSFWMonitorGUI(self)
                
                # GUI 创建完成后，等待模型加载完成再关闭 splash
                if self.splash:
                    if self.model_loader:
                        # 使用异步方式等待
                        self.splash.root.after(100, close_splash_when_ready)
                    else:
                        # 没有使用异步加载器，直接关闭
                        self.splash.update_status("启动完成", "准备就绪")
                        import time
                        time.sleep(0.3)
                        self.splash.close()
                        self.splash = None
                
                # 如果配置为启动时自动监控
                if self.config.start_on_launch:
                    print("配置为自动启动监控")
                    self.start_monitoring()
                
                # 运行 GUI
                self.gui.run()
            except Exception as e:
                print(f"GUI 启动失败: {e}")
                import traceback
                traceback.print_exc()
                # 确保关闭 splash
                if self.splash:
                    self.splash.close()
                    self.splash = None
            return
         
        # 托盘模式（原有逻辑）
        # 创建菜单和图标
        menu = self.create_menu()
        image = self.create_image()
         
        # 创建托盘图标
        self.icon = pystray.Icon("nsfw-content-engagement-tracker", image, "NSFW Content Engagement Tracker", menu)
        print("托盘图标已创建")
         
        # 确保正确设置控制台可见状态
        # 首先检查是否存在控制台窗口
        hwnd = ctypes.windll.kernel32.GetConsoleWindow()
        if hwnd != 0:
            self.console_visible = True
        else:
            self.console_visible = False
         
        # 如果配置为启动时自动监控
        if self.config.start_on_launch:
            print("配置为自动启动监控")
            self.start_monitoring()
         
        # 如果配置为启动时隐藏控制台窗口
        if self.config.hide_console_on_start and hwnd != 0:
            # 短暂延迟以确保所有初始化日志都已打印
            import threading
            threading.Timer(1.0, self.hide_console).start()
         
        # 运行托盘图标事件循环
        print("启动托盘图标事件循环...")
        try:
            # 使用try-except捕获所有可能的异常，特别是KeyboardInterrupt
            self.icon.run()
        except KeyboardInterrupt:
            print("检测到键盘中断，正在优雅退出...")
            self.exit_program()
        except Exception as e:
            print(f"事件循环异常: {e}")
            import traceback
            traceback.print_exc()
            # 确保在异常情况下也能正确清理资源
            self.exit_program()
 
def main():
    """应用程序主入口 - 默认启动 GUI 界面"""
    print("启动 NSFW Content Engagement Tracker...")
    
    # 检查命令行参数，默认使用 GUI 模式
    use_gui = True  # 默认启用 GUI
    
    if len(sys.argv) > 1:
        if sys.argv[1] == '--tray':
            use_gui = False
            print("使用托盘模式")
        elif sys.argv[1] == '--gui':
            use_gui = True
            print("使用 GUI 模式")
    else:
        print("使用 GUI 模式（添加 --tray 参数启用托盘模式）")
    
    # 显示启动加载界面（仅 GUI 模式）
    splash = None
    if use_gui:
        try:
            from splash_screen import show_splash_screen
            splash = show_splash_screen()
            splash.update_status("正在初始化...", "加载配置文件")
        except Exception as e:
            print(f"无法显示启动界面: {e}")
            splash = None
    
    # 检测模型是否存在
    if splash:
        splash.update_status("正在检测模型...", "检查 AI 模型文件")
        
        # 创建临时检测器实例来检查模型
        script_dir = os.path.dirname(os.path.abspath(__file__))
        model_cache_dir = os.path.join(script_dir, "models")
        model_local_path = os.path.join(model_cache_dir, "models--Falconsai--nsfw_image_detection")
        
        if not os.path.exists(model_local_path):
            print("未检测到模型，将在启动时下载...")
            splash.update_status("准备下载模型...", "首次运行需要下载约90MB")
        else:
            print("检测到本地模型")
            splash.update_status("模型已就绪", "从本地加载")
     
    # 全局异常捕获，确保程序不会在启动时直接崩溃
    try:
        # 创建应用实例（不启动模型加载）
        if splash:
            splash.update_status("正在初始化...", "创建应用实例")
        
        app = NSFWMonitorApp(use_gui=use_gui, splash=splash)
        
        # 使用启动管理器来协调所有启动任务
        if use_gui and splash:
            from startup_manager import create_startup_sequence
            
            # 创建启动序列
            startup_mgr = create_startup_sequence(app, splash)
            
            # 定义完成回调
            def on_startup_complete():
                """启动完成后的回调"""
                print("\n✓ 启动序列完成")
                
                # 标记模型已加载
                if app.detector.detector:
                    app.detector.model_loaded = True
                    app.detector.transformers_available = True
                    app.detector.torch_available = True
                
                # 在主线程中关闭 splash 并启动 GUI
                if splash and hasattr(splash, 'root'):
                    def close_and_run():
                        """关闭 splash 并启动 GUI"""
                        splash.update_status("启动完成", "准备就绪")
                        
                        # 使用 after 延迟关闭，而不是 sleep
                        def actually_close():
                            splash.close()
                            app.splash = None
                            
                            # 启动 GUI
                            try:
                                from gui_app import NSFWMonitorGUI
                                app.gui = NSFWMonitorGUI(app)
                                
                                if app.config.start_on_launch:
                                    print("配置为自动启动监控")
                                    app.start_monitoring()
                                
                                app.gui.run()
                            except Exception as e:
                                print(f"GUI 启动失败: {e}")
                                import traceback
                                traceback.print_exc()
                        
                        # 500ms 后关闭
                        splash.root.after(500, actually_close)
                    
                    splash.root.after(100, close_and_run)
            
            # 运行启动任务
            startup_mgr.run_tasks(on_complete=on_startup_complete)
            
            # 运行 splash 事件循环（等待启动完成）
            splash.root.mainloop()
        else:
            # 托盘模式或没有 splash，直接运行
            app.run()
        
         
    except KeyboardInterrupt:
        print("用户中断操作")
    except Exception as e:
        print(f"应用程序发生错误: {e}")
        import traceback
        traceback.print_exc()
        # 尝试写入错误日志
        try:
            import time
            with open('error_log.txt', 'a') as f:
                f.write(f"\n错误时间: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"错误信息: {str(e)}\n")
                traceback.print_exc(file=f)
                f.write("-" * 50 + "\n")
            print("错误详情已写入error_log.txt")
        except:
            print("无法写入错误日志")
         
        input("按回车键退出...")
    finally:
        print("应用程序已退出")
 
if __name__ == "__main__":
    main()