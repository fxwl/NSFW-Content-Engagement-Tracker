#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
配置管理模块

"""

import json
import os
from datetime import datetime


class ConfigManager:
    """配置管理器"""
    
    def __init__(self, config_file="data/config.json"):
        """初始化配置管理器"""
        # 确保 data 目录存在
        config_dir = os.path.dirname(config_file)
        if config_dir and not os.path.exists(config_dir):
            os.makedirs(config_dir)
        
        self.config_file = config_file
        self.config = self._load_config()
    
    def _get_default_config(self):
        """获取默认配置"""
        return {
            "sensitivity": 0.45,  # 降低阈值，提高敏感度（原 0.6）
            "check_interval": 3,
            "monitor_mode": "hybrid",  # 默认使用混合模式（活动窗口70% + 全屏30%）
            "alert_text": "🔥 发现色图！",
            "start_on_launch": False,  # 默认不自动启动
            "auto_start_monitoring": True,  # 启动后自动开始监控
            "minimize_to_tray": True,  # 默认最小化到托盘
            "hide_console_on_start": True,
            "alert_cooldown": 60,
            "enable_popup": False,  # 默认不弹窗
            "last_share_reminder_date": None,  # 上次分享提醒日期
            "share_reminder_threshold": 0.8,  # 分享提醒阈值（80%）
        }
    
    def _load_config(self):
        """加载配置文件"""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    # 合并默认配置（确保新增的配置项存在）
                    default_config = self._get_default_config()
                    for key, value in default_config.items():
                        if key not in config:
                            config[key] = value
                    # 保存更新后的配置
                    self._save_config_internal(config)
                    return config
            except Exception as e:
                print(f"加载配置文件失败: {e}，使用默认配置")
                config = self._get_default_config()
                self._save_config_internal(config)
                return config
        else:
            print(f"配置文件不存在，创建默认配置: {self.config_file}")
            config = self._get_default_config()
            self._save_config_internal(config)
            return config
    
    def _save_config_internal(self, config):
        """内部保存配置方法"""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=4, ensure_ascii=False)
        except Exception as e:
            print(f"保存配置文件失败: {e}")
    
    def save_config(self):
        """保存配置到文件"""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=4, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"保存配置文件失败: {e}")
            return False
    
    def get(self, key, default=None):
        """获取配置项"""
        return self.config.get(key, default)
    
    def set(self, key, value):
        """设置配置项"""
        self.config[key] = value
        self.save_config()
    
    def should_show_share_reminder(self):
        """判断是否应该显示分享提醒"""
        today = datetime.now().strftime('%Y-%m-%d')
        last_date = self.config.get('last_share_reminder_date')
        
        if last_date != today:
            return True
        return False
    
    def mark_share_reminder_shown(self):
        """标记已显示分享提醒"""
        today = datetime.now().strftime('%Y-%m-%d')
        self.set('last_share_reminder_date', today)
