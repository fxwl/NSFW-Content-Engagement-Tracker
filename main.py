#!/usr/bin/env python
# -*- coding: utf-8 -*-
 
 
import os
os.environ['TF_ENABLE_ONEDNN_OPTS'] = '0'
import sys
import time
import threading
import ctypes
from PIL import ImageGrab, Image, ImageDraw
import pystray
from pystray import MenuItem as item
 
 
print("准备导入TensorFlow和nsfwpy...")
 
try:
    import tensorflow as tf
    tf_version = getattr(tf, '__version__', '未知版本')
    print(f"TensorFlow版本: {tf_version}")
except Exception as e:
    print(f"TensorFlow导入时出错: {e}")
    print("尝试继续加载其他依赖...")
 
# 尝试导入nsfwpy
try:
    from nsfwpy import NSFW
    print("nsfwpy库导入成功")
except Exception as e:
    print(f"nsfwpy导入时出错: {e}")
    print("警告: nsfwpy库未正确安装，程序可能无法正常工作")
 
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
    """NSFW检测器 - 仅使用真实模型"""
    def __init__(self, model_path=None):
        print("初始化NSFW检测器（使用真实模型）...")
        self.detector = None
        self.tf_available = False
        self.nsfwpy_available = False
        
        # 设置模型路径到项目根目录
        if model_path is None:
            # 获取当前脚本所在目录
            script_dir = os.path.dirname(os.path.abspath(__file__))
            # 设置模型目录为项目根目录下的 models 文件夹
            self.model_path = os.path.join(script_dir, "models")
            # 确保目录存在
            os.makedirs(self.model_path, exist_ok=True)
            print(f"模型将保存到: {self.model_path}")
        else:
            self.model_path = model_path
         
        # 检查依赖是否可用
        try:
            import tensorflow as tf
            self.tf_available = True
        except:
            pass
             
        try:
            from nsfwpy import NSFW
            self.nsfwpy_available = True
        except:
            pass
             
        if self.tf_available and self.nsfwpy_available:
            self.initialize_detector()
        else:
            print("警告: 缺少必要依赖，NSFW检测功能将不可用")
            if not self.tf_available:
                print("  - TensorFlow未正确安装")
            if not self.nsfwpy_available:
                print("  - nsfwpy未正确安装")
     
    def initialize_detector(self):
        """初始化真实的NSFW模型"""
        progress_window = None
        try:
            print("正在加载nsfwpy模型...")
             
            # 仅在TensorFlow可用时尝试GPU配置
            if self.tf_available:
                import tensorflow as tf
                # 限制TensorFlow内存使用
                try:
                    gpus = tf.config.experimental.list_physical_devices('GPU')
                    if gpus:
                        try:
                            for gpu in gpus:
                                tf.config.experimental.set_memory_growth(gpu, True)
                            print("已设置GPU内存增长模式")
                        except RuntimeError as e:
                            print(f"GPU内存配置失败: {e}")
                except Exception as e:
                    print(f"TensorFlow GPU配置时出错: {e}")
             
            # 仅在nsfwpy可用时尝试初始化
            if self.nsfwpy_available:
                from nsfwpy import NSFW
                
                # 定义模型路径（优先使用项目目录）
                project_model_path = os.path.join(self.model_path, "model.onnx")
                default_model_path = os.path.expanduser("~/AppData/Local/nsfwpy/model.onnx")
                
                # 按优先级查找模型文件
                model_to_use = None
                
                # 1. 优先使用项目目录的模型
                if os.path.exists(project_model_path):
                    file_size = os.path.getsize(project_model_path) / (1024 * 1024)  # MB
                    print(f"找到模型文件: {project_model_path}")
                    print(f"文件大小: {file_size:.1f} MB")
                    
                    # 检查文件大小是否合理
                    if file_size >= 10:  # 至少 10MB
                        model_to_use = project_model_path
                        print("✓ 使用项目目录的模型文件")
                    else:
                        print("⚠ 警告: 项目目录的模型文件大小异常，尝试使用系统默认位置")
                
                # 2. 如果项目目录没有，尝试使用系统默认位置
                if not model_to_use and os.path.exists(default_model_path):
                    file_size = os.path.getsize(default_model_path) / (1024 * 1024)  # MB
                    print(f"找到模型文件: {default_model_path}")
                    print(f"文件大小: {file_size:.1f} MB")
                    
                    if file_size >= 10:
                        model_to_use = default_model_path
                        print("✓ 使用系统默认位置的模型文件")
                        
                        # 复制到项目目录作为备份
                        try:
                            import shutil
                            print(f"复制模型到项目目录: {project_model_path}")
                            shutil.copy2(default_model_path, project_model_path)
                            print(f"✓ 模型已备份到项目目录")
                        except Exception as copy_error:
                            print(f"备份失败: {copy_error}（不影响使用）")
                    else:
                        print("⚠ 警告: 模型文件大小异常，可能已损坏")
                        print("正在删除损坏的文件...")
                        try:
                            os.remove(default_model_path)
                            print("✓ 已删除损坏的模型文件")
                        except Exception as del_error:
                            print(f"✗ 删除失败: {del_error}")
                
                # 3. 如果找到了有效的模型文件，直接加载
                if model_to_use:
                    print(f"加载模型: {model_to_use}")
                    self.detector = NSFW(model_to_use)
                else:
                    # 4. 没有找到模型，让 nsfwpy 自动下载
                    print("未找到模型文件，nsfwpy 将自动下载...")
                    print(f"下载位置: {default_model_path}")
                    
                    # 显示下载进度窗口
                    try:
                        from download_progress import show_download_progress
                        progress_window = show_download_progress()
                        progress_window.update_status("正在下载模型文件...")
                    except:
                        progress_window = None
                    
                    self.detector = NSFW()
                    
                    # 下载完成后，复制到项目目录
                    try:
                        import shutil
                        import time
                        
                        if progress_window:
                            progress_window.update_status("下载完成，正在保存...")
                        
                        time.sleep(2)  # 等待下载完成
                        
                        if os.path.exists(default_model_path):
                            print(f"复制模型到项目目录: {project_model_path}")
                            shutil.copy2(default_model_path, project_model_path)
                            print(f"✓ 模型已保存到项目目录")
                            
                            if progress_window:
                                progress_window.update_status("模型保存成功！")
                                time.sleep(1)
                    except Exception as copy_error:
                        print(f"备份模型失败: {copy_error}（不影响使用）")
                    finally:
                        if progress_window:
                            progress_window.close()
                
                print("✓ NSFW模型加载成功")
        except Exception as e:
            # 关闭进度窗口
            if progress_window:
                try:
                    progress_window.close()
                except:
                    pass
            
            error_msg = str(e)
            print(f"NSFW模型加载失败: {e}")
            
            # 检查是否是模型文件损坏的错误
            if "ModelProto does not have a graph" in error_msg or "Load model" in error_msg:
                print()
                print("=" * 60)
                print("⚠ 模型文件已损坏！")
                print("=" * 60)
                print()
                print("解决方案:")
                print("  1. 手动删除以下文件:")
                print(f"     {project_model_path}")
                print(f"     {default_model_path}")
                print("  2. 然后重新运行程序，会自动重新下载")
                print()
                print("=" * 60)
            
            import traceback
            traceback.print_exc()
 
     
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
        """捕获活动窗口"""
        try:
            print("正在捕获活动窗口...")
            # 简化版本，仍然捕获整个屏幕
            image = ImageGrab.grab()
            print(f"成功捕获活动窗口区域，尺寸: {image.size}")
            return image
        except Exception as e:
            print(f"活动窗口捕获失败: {e}")
            return None
     
    def detect_nsfw(self, image):
        """执行NSFW检测（仅使用真实模型）"""
        print("执行NSFW检测...")
         
        if not image:
            print("没有图像可检测")
            return None
         
        # 检查依赖是否可用
        if not self.tf_available or not self.nsfwpy_available:
            print("警告: 缺少必要依赖，无法执行NSFW检测")
            # 返回安全的默认值，避免程序崩溃
            return {
                'safe': 0.0,
                'nsfw': 0.0,
                'details': {"error": "缺少TensorFlow或nsfwpy依赖"}
            }
         
        if not self.detector:
            print("警告: 真实模型未加载，尝试重新初始化...")
            self.initialize_detector()
            if not self.detector:
                print("错误: 无法加载NSFW模型，检测失败")
                # 返回安全的默认值，避免程序崩溃
                return {
                    'safe': 0.0,
                    'nsfw': 0.0,
                    'details': {"error": "无法初始化NSFW模型"}
                }
         
        try:
            print("使用真实NSFW模型进行检测...")
            start_time = time.time()
             
            # 优化图像处理以减少内存使用
            max_size = 1024  # 限制图像最大尺寸以减少内存消耗
            if max(image.size) > max_size:
                print(f"图像尺寸过大 ({image.size})，调整大小...")
                image.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
                print(f"调整后的图像尺寸: {image.size}")
             
            # 使用真实模型检测
            result = self.detector.predict_pil_image(image)
            end_time = time.time()
             
            print(f"检测完成，耗时: {end_time - start_time:.2f}秒")
            print(f"原始检测结果类型: {type(result)}")
             
            # 增强防御性编程，处理可能的元组或其他数据类型
            nsfw_score = 0.0
            safe_score = 0.0
             
            # 检查result是否为字典类型
            if isinstance(result, dict):
                print(f"检测结果是字典，键: {list(result.keys())}")
                # 使用get方法安全访问字典键，设置默认值
                try:
                    nsfw_score = (float(result.get('porn', 0)) +
                                float(result.get('hentai', 0)) +
                                float(result.get('sexy', 0)))
                    safe_score = (float(result.get('neutral', 0)) +
                                float(result.get('drawing', 0)))
                except (ValueError, TypeError) as e:
                    print(f"转换分数时出错: {e}")
            # 检查result是否为元组类型
            elif isinstance(result, tuple):
                print(f"检测结果是元组，长度: {len(result)}")
                # 更安全地处理元组索引
                try:
                    # 只访问确保存在的索引，避免越界
                    nsfw_score = 0.0
                    safe_score = 0.0
                     
                    # 动态根据元组长度计算分数
                    if len(result) >= 1:
                        nsfw_score += float(result[0]) if result[0] is not None else 0
                    if len(result) >= 2:
                        nsfw_score += float(result[1]) if result[1] is not None else 0
                    if len(result) >= 3:
                        nsfw_score += float(result[2]) if result[2] is not None else 0
                    if len(result) >= 4:
                        safe_score += float(result[3]) if result[3] is not None else 0
                    if len(result) >= 5:
                        safe_score += float(result[4]) if result[4] is not None else 0
                except (ValueError, TypeError) as e:
                    print(f"转换元组分数时出错: {e}")
            # 检查是否为其他可迭代类型
            elif hasattr(result, '__iter__') and not isinstance(result, (str, bytes)):
                print(f"检测结果是可迭代对象，类型: {type(result)}")
                try:
                    # 转换为列表并安全处理
                    result_list = list(result)
                    print(f"转换为列表后的长度: {len(result_list)}")
                    # 只使用前5个元素（如果存在）
                    for i, value in enumerate(result_list[:5]):
                        try:
                            value_float = float(value) if value is not None else 0
                            if i < 3:  # 前3个认为是NSFW类别
                                nsfw_score += value_float
                            else:  # 后2个认为是安全类别
                                safe_score += value_float
                        except (ValueError, TypeError):
                            print(f"元素 {i} 无法转换为浮点数")
                except Exception as e:
                    print(f"处理可迭代结果时出错: {e}")
            else:
                print(f"警告: 未知的结果类型，无法计算分数")
             
            print(f"NSFW总分: {nsfw_score:.4f}")
            print(f"安全内容总分: {safe_score:.4f}")
             
            # 构建详细的分类信息
            detailed_info = {}
             
            # 根据结果类型构建详细信息
            if isinstance(result, dict):
                # 字典类型 - 保存各类别的具体分数
                categories = ['porn', 'hentai', 'sexy', 'neutral', 'drawing']
                for cat in categories:
                    if cat in result:
                        detailed_info[cat] = float(result[cat]) if result[cat] is not None else 0.0
            elif isinstance(result, tuple) or (hasattr(result, '__iter__') and not isinstance(result, (str, bytes))):
                # 元组或可迭代类型 - 映射到标准类别
                result_list = list(result) if not isinstance(result, tuple) else result
                category_names = ['porn', 'hentai', 'sexy', 'neutral', 'drawing']
                for i, name in enumerate(category_names):
                    if i < len(result_list):
                        detailed_info[name] = float(result_list[i]) if result_list[i] is not None else 0.0
             
            # 添加总分信息
            detailed_info['total_nsfw'] = nsfw_score
            detailed_info['total_safe'] = safe_score
            detailed_info['result_type'] = str(type(result))
             
            return {
                'safe': safe_score,
                'nsfw': nsfw_score,
                'details': detailed_info
            }
             
        except IndexError as e:
            print(f"索引错误 (可能是元组索引越界): {e}")
            import traceback
            traceback.print_exc()
            # 返回默认值避免程序崩溃
            return {
                'safe': 0.0,
                'nsfw': 0.0,
                'details': f"IndexError: {str(e)}"
            }
        except (MemoryError, OverflowError) as e:
            print(f"内存或溢出错误: {e}")
            import traceback
            traceback.print_exc()
            return {
                'safe': 0.0,
                'nsfw': 0.0,
                'details': f"内存错误: {str(e)}"
            }
        except Exception as e:
            print(f"检测过程中出错: {e}")
            import traceback
            traceback.print_exc()
            # 返回安全的默认值，避免程序崩溃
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
                # 关闭模型
                if hasattr(self.detector, 'close'):
                    self.detector.close()
                elif hasattr(self.detector, '__exit__'):
                    self.detector.__exit__(None, None, None)
        except Exception as e:
            print(f"清理资源时出错: {e}")
 
class NSFWMonitorApp:
    """NSFW Content Engagement Tracker 应用"""
    def __init__(self, use_gui=False):
        print("初始化 NSFW Content Engagement Tracker...")
        self.config = Config()
        self.detector = NSFWDetector()
        self.running = False
        self.thread = None
        self.icon = None
        self.console_visible = True  # 控制台窗口可见性状态
        self.use_gui = use_gui
        self.gui = None
        self.last_alert_time = 0  # 上次弹窗时间
        self.last_share_check_time = 0  # 上次检查分享提醒的时间
        
        # 初始化数据库
        if use_gui:
            try:
                from nsfw_db import NSFWDatabase
                self.db = NSFWDatabase()
                print("数据库初始化成功")
            except Exception as e:
                print(f"数据库初始化失败: {e}")
                self.db = None
        else:
            self.db = None
        
        print(f"配置已设置: 敏感度={self.config.sensitivity}, 检测间隔={self.config.check_interval}秒")
        self.log_message("应用初始化完成")
     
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
                    if self.config.monitor_mode == 'active_window':
                        image = self.detector.capture_active_window()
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
                        current_time = time.time()
                        time_since_last_alert = current_time - self.last_alert_time
                        
                        print(f"⚠ 检测到不适宜内容！NSFW分数: {nsfw_score:.4f} (阈值: {self.config.sensitivity})")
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
                        print(f"✓ 内容安全 - NSFW分数: {nsfw_score:.4f}")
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
                self.gui = NSFWMonitorGUI(self)
                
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
     
    # 全局异常捕获，确保程序不会在启动时直接崩溃
    try:
        # 创建并运行监控应用
        app = NSFWMonitorApp(use_gui=use_gui)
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