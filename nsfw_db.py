#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
NSFW 检测数据库管理模块

"""

import sqlite3
import os
from datetime import datetime, timedelta
import threading


class NSFWDatabase:
    """NSFW 检测数据库管理类"""
    
    def __init__(self, db_path="data/tracker.db"):
        """初始化数据库（统一数据库）"""
        # 确保 data 目录存在
        db_dir = os.path.dirname(db_path)
        if db_dir and not os.path.exists(db_dir):
            os.makedirs(db_dir)
        
        self.db_path = db_path
        self.lock = threading.Lock()
        self._init_database()
    
    def _get_connection(self):
        """获取数据库连接"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def _init_database(self):
        """初始化数据库表结构"""
        with self.lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # 创建检测记录表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS detection_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME NOT NULL,
                    nsfw_score REAL NOT NULL,
                    safe_score REAL NOT NULL,
                    is_nsfw INTEGER NOT NULL,
                    porn_score REAL DEFAULT 0,
                    hentai_score REAL DEFAULT 0,
                    sexy_score REAL DEFAULT 0,
                    neutral_score REAL DEFAULT 0,
                    drawing_score REAL DEFAULT 0,
                    details TEXT
                )
            ''')
            
            # 创建统计表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS daily_statistics (
                    date DATE PRIMARY KEY,
                    total_detections INTEGER DEFAULT 0,
                    nsfw_detections INTEGER DEFAULT 0,
                    safe_detections INTEGER DEFAULT 0,
                    max_nsfw_score REAL DEFAULT 0,
                    avg_nsfw_score REAL DEFAULT 0
                )
            ''')
            
            # 创建戒色记录表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS abstinence_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    start_date TEXT NOT NULL,
                    end_date TEXT,
                    days_lasted INTEGER DEFAULT 0,
                    nsfw_count INTEGER DEFAULT 0,
                    status TEXT DEFAULT 'active',
                    notes TEXT
                )
            ''')
            
            # 创建每日戒色统计表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS abstinence_daily_stats (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT NOT NULL UNIQUE,
                    nsfw_detections INTEGER DEFAULT 0,
                    total_checks INTEGER DEFAULT 0
                )
            ''')
            
            # 创建索引
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_timestamp 
                ON detection_records(timestamp)
            ''')
            
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_is_nsfw 
                ON detection_records(is_nsfw)
            ''')
            
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_abstinence_status 
                ON abstinence_records(status)
            ''')
            
            conn.commit()
            conn.close()
    
    def add_detection_record(self, nsfw_score, safe_score, is_nsfw, details=None):
        """
        添加检测记录
        
        Args:
            nsfw_score: NSFW 分数
            safe_score: 安全分数
            is_nsfw: 是否为 NSFW 内容 (1/0)
            details: 详细信息字典
        
        Returns:
            记录 ID
        """
        with self.lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            timestamp = datetime.now()
            
            # 提取详细分数
            porn_score = 0
            hentai_score = 0
            sexy_score = 0
            neutral_score = 0
            drawing_score = 0
            details_str = ""
            
            if details and isinstance(details, dict):
                porn_score = details.get('porn', 0)
                hentai_score = details.get('hentai', 0)
                sexy_score = details.get('sexy', 0)
                neutral_score = details.get('neutral', 0)
                drawing_score = details.get('drawing', 0)
                details_str = str(details)
            
            cursor.execute('''
                INSERT INTO detection_records 
                (timestamp, nsfw_score, safe_score, is_nsfw, 
                 porn_score, hentai_score, sexy_score, neutral_score, drawing_score, details)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (timestamp, nsfw_score, safe_score, is_nsfw,
                  porn_score, hentai_score, sexy_score, neutral_score, drawing_score, details_str))
            
            record_id = cursor.lastrowid
            
            # 更新每日统计
            date_str = timestamp.strftime('%Y-%m-%d')
            cursor.execute('''
                INSERT INTO daily_statistics (date, total_detections, nsfw_detections, safe_detections, max_nsfw_score, avg_nsfw_score)
                VALUES (?, 1, ?, ?, ?, ?)
                ON CONFLICT(date) DO UPDATE SET
                    total_detections = total_detections + 1,
                    nsfw_detections = nsfw_detections + ?,
                    safe_detections = safe_detections + ?,
                    max_nsfw_score = MAX(max_nsfw_score, ?),
                    avg_nsfw_score = (avg_nsfw_score * total_detections + ?) / (total_detections + 1)
            ''', (date_str, is_nsfw, 1 - is_nsfw, nsfw_score, nsfw_score,
                  is_nsfw, 1 - is_nsfw, nsfw_score, nsfw_score))
            
            conn.commit()
            conn.close()
            
            return record_id
    
    def get_total_statistics(self):
        """
        获取总体统计数据
        
        Returns:
            dict: 统计数据
        """
        with self.lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # 总检测次数
            cursor.execute('SELECT COUNT(*) as total FROM detection_records')
            total = cursor.fetchone()['total']
            
            # NSFW 检测次数
            cursor.execute('SELECT COUNT(*) as nsfw_count FROM detection_records WHERE is_nsfw = 1')
            nsfw_count = cursor.fetchone()['nsfw_count']
            
            # 安全检测次数
            safe_count = total - nsfw_count
            
            # 最高 NSFW 分数
            cursor.execute('SELECT MAX(nsfw_score) as max_score FROM detection_records')
            max_score = cursor.fetchone()['max_score'] or 0
            
            # 平均 NSFW 分数
            cursor.execute('SELECT AVG(nsfw_score) as avg_score FROM detection_records')
            avg_score = cursor.fetchone()['avg_score'] or 0
            
            # 今日统计
            today = datetime.now().strftime('%Y-%m-%d')
            cursor.execute('''
                SELECT total_detections, nsfw_detections, safe_detections 
                FROM daily_statistics WHERE date = ?
            ''', (today,))
            today_stats = cursor.fetchone()
            
            today_total = today_stats['total_detections'] if today_stats else 0
            today_nsfw = today_stats['nsfw_detections'] if today_stats else 0
            today_safe = today_stats['safe_detections'] if today_stats else 0
            
            conn.close()
            
            return {
                'total_detections': total,
                'nsfw_detections': nsfw_count,
                'safe_detections': safe_count,
                'max_nsfw_score': max_score,
                'avg_nsfw_score': avg_score,
                'today_total': today_total,
                'today_nsfw': today_nsfw,
                'today_safe': today_safe
            }
    
    def get_recent_records(self, limit=100):
        """
        获取最近的检测记录
        
        Args:
            limit: 返回记录数量
        
        Returns:
            list: 记录列表
        """
        with self.lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT * FROM detection_records 
                ORDER BY timestamp DESC 
                LIMIT ?
            ''', (limit,))
            
            records = [dict(row) for row in cursor.fetchall()]
            conn.close()
            
            return records
    
    def get_daily_statistics(self, days=7):
        """
        获取最近几天的统计数据
        
        Args:
            days: 天数
        
        Returns:
            list: 每日统计列表
        """
        with self.lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            start_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
            
            cursor.execute('''
                SELECT * FROM daily_statistics 
                WHERE date >= ?
                ORDER BY date DESC
            ''', (start_date,))
            
            stats = [dict(row) for row in cursor.fetchall()]
            conn.close()
            
            return stats
    
    def clear_old_records(self, days=30):
        """
        清理旧记录
        
        Args:
            days: 保留最近多少天的记录
        """
        with self.lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            cutoff_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d %H:%M:%S')
            
            cursor.execute('DELETE FROM detection_records WHERE timestamp < ?', (cutoff_date,))
            deleted = cursor.rowcount
            
            conn.commit()
            conn.close()
            
            return deleted
    
    def get_hourly_statistics_today(self):
        """
        获取今日每小时统计
        
        Returns:
            list: 每小时统计数据
        """
        with self.lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            today = datetime.now().strftime('%Y-%m-%d')
            
            cursor.execute('''
                SELECT 
                    strftime('%H', timestamp) as hour,
                    COUNT(*) as total,
                    SUM(is_nsfw) as nsfw_count,
                    AVG(nsfw_score) as avg_score
                FROM detection_records
                WHERE date(timestamp) = ?
                GROUP BY hour
                ORDER BY hour
            ''', (today,))
            
            stats = [dict(row) for row in cursor.fetchall()]
            conn.close()
            
            return stats
    
    def get_daily_analysis(self, date=None):
        """
        获取指定日期的详细分析
        
        Args:
            date: 日期字符串 (YYYY-MM-DD)，默认为今天
        
        Returns:
            dict: 详细分析数据
        """
        if date is None:
            date = datetime.now().strftime('%Y-%m-%d')
        
        with self.lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # 基本统计
            cursor.execute('''
                SELECT 
                    COUNT(*) as total,
                    SUM(is_nsfw) as nsfw_count,
                    AVG(nsfw_score) as avg_nsfw,
                    MAX(nsfw_score) as max_nsfw,
                    MIN(nsfw_score) as min_nsfw
                FROM detection_records
                WHERE date(timestamp) = ?
            ''', (date,))
            
            basic_stats = dict(cursor.fetchone())
            
            # 每小时分布
            cursor.execute('''
                SELECT 
                    strftime('%H', timestamp) as hour,
                    COUNT(*) as count,
                    SUM(is_nsfw) as nsfw_count
                FROM detection_records
                WHERE date(timestamp) = ?
                GROUP BY hour
                ORDER BY hour
            ''', (date,))
            
            hourly_dist = [dict(row) for row in cursor.fetchall()]
            
            # 危险时段（NSFW检测最多的时段）
            cursor.execute('''
                SELECT 
                    strftime('%H', timestamp) as hour,
                    SUM(is_nsfw) as nsfw_count
                FROM detection_records
                WHERE date(timestamp) = ? AND is_nsfw = 1
                GROUP BY hour
                ORDER BY nsfw_count DESC
                LIMIT 3
            ''', (date,))
            
            danger_hours = [dict(row) for row in cursor.fetchall()]
            
            conn.close()
            
            return {
                'date': date,
                'basic_stats': basic_stats,
                'hourly_distribution': hourly_dist,
                'danger_hours': danger_hours
            }
