#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
PDF 导出模块

"""

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from datetime import datetime
import os


class PDFExporter:
    """PDF 导出器"""
    
    def __init__(self):
        """初始化 PDF 导出器"""
        # 注册中文字体（使用系统字体）
        try:
            # Windows 系统字体
            font_path = "C:\\Windows\\Fonts\\simhei.ttf"  # 黑体
            if os.path.exists(font_path):
                pdfmetrics.registerFont(TTFont('SimHei', font_path))
                self.chinese_font = 'SimHei'
            else:
                # 如果没有黑体，尝试使用宋体
                font_path = "C:\\Windows\\Fonts\\simsun.ttc"
                if os.path.exists(font_path):
                    pdfmetrics.registerFont(TTFont('SimSun', font_path))
                    self.chinese_font = 'SimSun'
                else:
                    self.chinese_font = 'Helvetica'
        except:
            self.chinese_font = 'Helvetica'
    
    def export_daily_report(self, analysis_data, filename):
        """
        导出每日分析报告
        
        Args:
            analysis_data: 分析数据字典
            filename: 输出文件名
        
        Returns:
            bool: 是否成功
        """
        try:
            doc = SimpleDocTemplate(filename, pagesize=A4)
            story = []
            
            # 创建样式
            styles = getSampleStyleSheet()
            
            # 标题样式
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontName=self.chinese_font,
                fontSize=24,
                textColor=colors.HexColor('#FFA500'),  # 橙黄色
                spaceAfter=30,
                alignment=TA_CENTER
            )
            
            # 正文样式
            normal_style = ParagraphStyle(
                'CustomNormal',
                parent=styles['Normal'],
                fontName=self.chinese_font,
                fontSize=12,
                leading=20
            )
            
            # 标题
            title = Paragraph(f"NSFW Content Engagement 分析报告", title_style)
            story.append(title)
            
            subtitle = Paragraph(f"日期: {analysis_data['date']}", normal_style)
            story.append(subtitle)
            story.append(Spacer(1, 20))
            
            # 基本统计
            basic = analysis_data['basic_stats']
            
            story.append(Paragraph("【基本统计】", ParagraphStyle(
                'SectionTitle',
                parent=normal_style,
                fontSize=16,
                textColor=colors.HexColor('#FF8C00'),  # 深橙色
                spaceAfter=10
            )))
            
            basic_data = [
                ['项目', '数值'],
                ['总观看次数', str(basic['total'] or 0)],
                ['色图次数', str(basic['nsfw_count'] or 0)],
                ['健康内容', str((basic['total'] or 0) - (basic['nsfw_count'] or 0))],
            ]
            
            if basic['total'] and basic['total'] > 0:
                danger_rate = (basic['nsfw_count'] or 0) / basic['total'] * 100
                basic_data.extend([
                    ['色图指数', f"{danger_rate:.2f}%"],
                    ['平均NSFW分数', f"{basic['avg_nsfw']:.4f}"],
                    ['最高NSFW分数', f"{basic['max_nsfw']:.4f}"],
                    ['最低NSFW分数', f"{basic['min_nsfw']:.4f}"],
                ])
            
            basic_table = Table(basic_data, colWidths=[8*cm, 8*cm])
            basic_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#FFD700')),  # 金黄色
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, -1), self.chinese_font),
                ('FONTSIZE', (0, 0), (-1, 0), 14),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            
            story.append(basic_table)
            story.append(Spacer(1, 20))
            
            # 危险时段
            story.append(Paragraph("【高能时段 TOP 3】", ParagraphStyle(
                'SectionTitle',
                parent=normal_style,
                fontSize=16,
                textColor=colors.HexColor('#FF8C00'),  # 深橙色
                spaceAfter=10
            )))
            
            if analysis_data['danger_hours']:
                danger_data = [['排名', '时段', '色图次数']]
                for i, hour_stat in enumerate(analysis_data['danger_hours'], 1):
                    hour = hour_stat['hour']
                    count = hour_stat['nsfw_count']
                    danger_data.append([str(i), f"{hour}:00 - {int(hour)+1}:00", str(count)])
                
                danger_table = Table(danger_data, colWidths=[3*cm, 8*cm, 5*cm])
                danger_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#FFA500')),  # 橙色
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, -1), self.chinese_font),
                    ('FONTSIZE', (0, 0), (-1, 0), 12),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#FFFACD')),  # 柠檬黄
                    ('GRID', (0, 0), (-1, -1), 1, colors.black)
                ]))
                
                story.append(danger_table)
            else:
                story.append(Paragraph("今日暂无色图检测", normal_style))
            
            story.append(Spacer(1, 20))
            
            # 每小时分布
            story.append(Paragraph("【每小时观看分布】", ParagraphStyle(
                'SectionTitle',
                parent=normal_style,
                fontSize=16,
                textColor=colors.HexColor('#FF8C00'),  # 深橙色
                spaceAfter=10
            )))
            
            if analysis_data['hourly_distribution']:
                hourly_data = [['时段', '总次数', '色图', '健康']]
                for hour_stat in analysis_data['hourly_distribution']:
                    hour = hour_stat['hour']
                    total = hour_stat['count']
                    nsfw = hour_stat['nsfw_count'] or 0
                    safe = total - nsfw
                    hourly_data.append([f"{hour}:00", str(total), str(nsfw), str(safe)])
                
                hourly_table = Table(hourly_data, colWidths=[4*cm, 4*cm, 4*cm, 4*cm])
                hourly_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#FFD700')),  # 金黄色
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, -1), self.chinese_font),
                    ('FONTSIZE', (0, 0), (-1, 0), 12),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#FFFACD')),  # 柠檬黄
                    ('GRID', (0, 0), (-1, -1), 1, colors.black)
                ]))
                
                story.append(hourly_table)
            else:
                story.append(Paragraph("今日暂无观看记录", normal_style))
            
            story.append(Spacer(1, 20))
            
            # 观看建议
            if basic['total'] and basic['total'] > 0:
                danger_rate = (basic['nsfw_count'] or 0) / basic['total'] * 100
                
                story.append(Paragraph("【观看建议】", ParagraphStyle(
                    'SectionTitle',
                    parent=normal_style,
                    fontSize=16,
                    textColor=colors.HexColor('#FF8C00'),  # 深橙色
                    spaceAfter=10
                )))
                
                # 每10个点一个档次的话术
                if danger_rate >= 90:
                    suggestion = "色图指数90%+：传说中的色图大师！已达人类极限！"
                elif danger_rate >= 80:
                    suggestion = "色图指数80-90%：色图专家认证！这才是真正的老司机！"
                elif danger_rate >= 70:
                    suggestion = "色图指数70-80%：资深色图爱好者！继续保持这个势头！"
                elif danger_rate >= 60:
                    suggestion = "色图指数60-70%：色图达人级别！已经很不错了！"
                elif danger_rate >= 50:
                    suggestion = "色图指数50-60%：色图爱好者！正在通往大师的路上！"
                elif danger_rate >= 40:
                    suggestion = "色图指数40-50%：色图入门者！还有很大提升空间！"
                elif danger_rate >= 30:
                    suggestion = "色图指数30-40%：色图新手！建议多看多学习！"
                elif danger_rate >= 20:
                    suggestion = "色图指数20-30%：色图萌新！需要加强训练！"
                elif danger_rate >= 10:
                    suggestion = "色图指数10-20%：色图初学者！路还很长，加油！"
                else:
                    suggestion = "色图指数0-10%：太健康了！生活需要调剂，建议多看点色图！"
                
                story.append(Paragraph(suggestion, normal_style))
            
            # 页脚
            story.append(Spacer(1, 30))
            footer = Paragraph(
                f"报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
                ParagraphStyle(
                    'Footer',
                    parent=normal_style,
                    fontSize=10,
                    textColor=colors.grey,
                    alignment=TA_CENTER
                )
            )
            story.append(footer)
            
            # 生成 PDF
            doc.build(story)
            return True
            
        except Exception as e:
            print(f"PDF 导出失败: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def export_abstinence_report(self, records, stats, filename):
        """
        导出戒色记录报告
        
        Args:
            records: 戒色记录列表
            stats: 统计数据字典
            filename: 输出文件名
        
        Returns:
            bool: 是否成功
        """
        try:
            doc = SimpleDocTemplate(filename, pagesize=A4)
            story = []
            
            # 创建样式
            styles = getSampleStyleSheet()
            
            # 标题样式（绿色主题）
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontName=self.chinese_font,
                fontSize=24,
                textColor=colors.HexColor('#2E7D32'),  # 深绿色
                spaceAfter=30,
                alignment=TA_CENTER
            )
            
            # 正文样式
            normal_style = ParagraphStyle(
                'CustomNormal',
                parent=styles['Normal'],
                fontName=self.chinese_font,
                fontSize=12,
                leading=20
            )
            
            # 标题
            title = Paragraph(f"戒色记录报告", title_style)
            story.append(title)
            
            subtitle = Paragraph(f"导出时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", normal_style)
            story.append(subtitle)
            story.append(Spacer(1, 20))
            
            # 总体统计
            story.append(Paragraph("【总体统计】", ParagraphStyle(
                'SectionTitle',
                parent=normal_style,
                fontSize=16,
                textColor=colors.HexColor('#388E3C'),  # 绿色
                spaceAfter=10
            )))
            
            stats_data = [
                ['统计项目', '数值'],
                ['总周期数', f"{stats['total_periods']} 次"],
                ['历史最佳记录', f"{stats['max_days']} 天"],
                ['平均坚持时长', f"{stats['avg_days']} 天"],
                ['累计色图检测', f"{stats['total_nsfw']} 次"],
            ]
            
            stats_table = Table(stats_data, colWidths=[8*cm, 8*cm])
            stats_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#81C784')),  # 浅绿色
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, -1), self.chinese_font),
                ('FONTSIZE', (0, 0), (-1, 0), 14),
                ('FONTSIZE', (0, 1), (-1, -1), 12),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#E8F5E9')),  # 极浅绿色
                ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#4CAF50'))  # 绿色边框
            ]))
            
            story.append(stats_table)
            story.append(Spacer(1, 20))
            
            # 戒色记录详情
            story.append(Paragraph(f"【戒色记录详情】（共 {len(records)} 条）", ParagraphStyle(
                'SectionTitle',
                parent=normal_style,
                fontSize=16,
                textColor=colors.HexColor('#388E3C'),  # 绿色
                spaceAfter=10
            )))
            
            if records:
                # 表头
                records_data = [['周期', '开始日期', '结束日期', '坚持天数', '色图次数', '状态']]
                
                # 数据行
                for idx, record in enumerate(records, 1):
                    start_date = record['start_date'][:16] if record['start_date'] else '--'
                    end_date = record['end_date'][:16] if record['end_date'] else '--'
                    days = f"{record['days_lasted']} 天"
                    nsfw_count = f"{record['nsfw_count']} 次"
                    status = "破戒" if record['status'] == 'relapsed' else "进行中"
                    
                    records_data.append([str(idx), start_date, end_date, days, nsfw_count, status])
                
                records_table = Table(records_data, colWidths=[2*cm, 4*cm, 4*cm, 3*cm, 3*cm, 2*cm])
                records_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#66BB6A')),  # 中绿色
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, -1), self.chinese_font),
                    ('FONTSIZE', (0, 0), (-1, 0), 11),
                    ('FONTSIZE', (0, 1), (-1, -1), 10),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#F1F8E9')),  # 极浅绿色
                    ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#4CAF50')),  # 绿色边框
                    ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#F1F8E9'), colors.HexColor('#E8F5E9')])  # 交替行色
                ]))
                
                story.append(records_table)
            else:
                story.append(Paragraph("暂无戒色记录", normal_style))
            
            story.append(Spacer(1, 20))
            
            # 鼓励语
            story.append(Paragraph("【鼓励寄语】", ParagraphStyle(
                'SectionTitle',
                parent=normal_style,
                fontSize=16,
                textColor=colors.HexColor('#388E3C'),  # 绿色
                spaceAfter=10
            )))
            
            if stats['max_days'] >= 30:
                encouragement = "★ 恭喜你！已经坚持了30天以上，这是一个了不起的成就！继续保持，你一定能做得更好！"
            elif stats['max_days'] >= 14:
                encouragement = "★ 很棒！已经坚持了2周以上，你正在养成良好的习惯！加油，继续前进！"
            elif stats['max_days'] >= 7:
                encouragement = "★ 不错！已经坚持了一周，这是一个好的开始！相信自己，你可以做到更好！"
            elif stats['max_days'] >= 3:
                encouragement = "★ 加油！已经迈出了第一步，坚持就是胜利！每一天都是新的进步！"
            else:
                encouragement = "★ 开始你的戒色之旅吧！相信自己，你一定能够成功！每一次尝试都是成长的机会！"
            
            story.append(Paragraph(encouragement, ParagraphStyle(
                'Encouragement',
                parent=normal_style,
                fontSize=13,
                textColor=colors.HexColor('#2E7D32'),  # 深绿色
                alignment=TA_CENTER,
                spaceAfter=10
            )))
            
            # 页脚
            story.append(Spacer(1, 30))
            footer = Paragraph(
                f"报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | NSFW Content Engagement Tracker",
                ParagraphStyle(
                    'Footer',
                    parent=normal_style,
                    fontSize=10,
                    textColor=colors.grey,
                    alignment=TA_CENTER
                )
            )
            story.append(footer)
            
            # 生成 PDF
            doc.build(story)
            return True
            
        except Exception as e:
            print(f"戒色记录PDF导出失败: {e}")
            import traceback
            traceback.print_exc()
            return False
