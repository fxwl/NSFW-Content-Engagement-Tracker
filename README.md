# NSFW Content Engagement Tracker

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)

基于 AI 的屏幕内容实时监控系统，提供实时分析和统计功能。

## 功能特性

- 🔍 实时屏幕内容检测
- 📊 详细统计和可视化  
- 📈 每日报告及 PDF 导出
- 🎯 系统托盘集成
- 📱 响应式 UI 设计
- 🎨 符合 WCAG AA/AAA 标准

## 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
```

### 运行

```bash
python main.py
```

## 使用说明

### 托盘操作
- **双击** → 显示/隐藏窗口
- **右键** → 打开菜单
- **关闭按钮** → 最小化到托盘（可配置）

### 主要功能
- ▶ 开始监控
- ⏸ 停止监控
- 📊 查看统计
- 📈 每日分析
- ⚙ 设置

## 项目结构

```
nsfw-content-engagement-tracker/
├── main.py              # 主入口
├── gui_app.py           # GUI 界面
├── nsfw_db.py           # 数据库
├── config_manager.py    # 配置管理
├── pdf_exporter.py      # PDF 导出
├── download_progress.py # 下载进度
├── build.py             # 构建脚本
├── icon.ico             # 图标
├── requirements.txt     # 依赖列表
├── LICENSE              # MIT 许可证
├── data/                # 数据目录
│   ├── config.json      # 配置文件
│   └── engagement_tracker.db  # 数据库
├── docs/                # 文档
└── models/              # AI 模型
```

## 技术栈

- **GUI**: Tkinter
- **AI**: TensorFlow + nsfwpy
- **数据库**: SQLite
- **托盘**: pystray
- **图像**: Pillow
- **PDF**: reportlab

## 配置

配置文件：`data/config.json`

```json
{
  "sensitivity": 0.6,
  "check_interval": 3,
  "alert_cooldown": 60,
  "enable_popup": false,
  "auto_start_monitoring": true,
  "minimize_to_tray": true
}
```

## 开发

### 环境要求
- Python 3.8+
- Windows 10/11
- 4GB+ 内存

### 构建
```bash
python build.py
```

## 贡献

欢迎提交 Issue 和 Pull Request！

## 许可证

本项目采用 [MIT 许可证](LICENSE)。

## 免责声明

本软件仅供教育和研究目的使用，使用风险自负。

---

**注意**：首次运行将下载 AI 模型（约 30MB）。
