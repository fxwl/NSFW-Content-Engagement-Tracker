# NSFW Content Engagement Tracker v1.1

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![Version](https://img.shields.io/badge/version-1.1.0-blue.svg)](VERSION.txt)

**基于 AI 的本地屏幕内容实时监控系统** - 提供实时分析、统计和戒色追踪功能

---

## 🔒 隐私保护声明

### ✅ 100% 本地运行，零隐私泄露风险

本项目**完全在您的本地计算机上运行**，所有数据处理均在本地完成：

- ✅ **AI 模型本地运行**：使用 Hugging Face Transformers 模型，完全离线推理
- ✅ **数据本地存储**：所有检测记录、统计数据、戒色记录均存储在本地 SQLite 数据库
- ✅ **无网络传输**：除首次下载模型外，运行期间不会上传任何数据到互联网
- ✅ **无第三方服务**：不依赖任何云服务或第三方 API
- ✅ **截图不保存**：屏幕截图仅用于实时检测，检测完成后立即释放，不会保存到磁盘
- ✅ **开源透明**：所有源代码公开，可自行审查

**您的隐私完全由您掌控！**

---

## 🆕 v1.1 新增功能

相比 v1.0 版本，v1.1 带来了以下重大更新：

### 1. 🏆 戒色追踪系统
- **戒色天数统计**：实时显示当前戒色天数
- **历史记录管理**：查看所有戒色周期的历史记录
- **统计分析**：历史最佳记录、平均坚持天数、色图检测次数
- **破戒记录**：支持手动记录破戒并开始新周期

### 2. 🚀 启动优化
- **启动加载界面**：美观的 Splash Screen，显示加载进度
- **异步模型加载**：后台加载 AI 模型，界面不卡顿
- **下载进度显示**：首次运行时实时显示模型下载进度（343MB）
- **启动速度提升**：优化启动流程，减少等待时间

### 3. 🎨 界面升级
- **优化风格设计**：现代化的卡片式布局
- **自适应布局**：支持不同屏幕尺寸自动调整
- **状态指示器**：圆形状态指示器，直观显示监控状态
- **今日统计卡片**：快速查看今日检测数据

### 4. 🔧 功能增强
- **混合检测模式**：活动窗口（70%）+ 全屏（30%）加权检测，更精准
- **敏感度优化**：默认阈值从 0.6 降低到 0.45，提高检测灵敏度
- **更好的模型**：使用 Falconsai/nsfw_image_detection（343MB），准确率更高
- **统一数据库**：所有数据存储在 `data/tracker.db`，便于管理

---

## 📋 功能特性

### 核心功能
- 🔍 **实时屏幕监控**：支持全屏、活动窗口、混合模式
- 🤖 **AI 智能检测**：基于 Transformers 的 NSFW 分类模型
- 📊 **详细统计分析**：总计、今日、每日、每小时统计
- 📈 **可视化报告**：图表展示，支持 PDF 导出
- 🏆 **戒色追踪**：记录戒色天数、历史记录、统计分析
- 🎯 **系统托盘集成**：最小化到托盘，后台运行
- ⚙️ **灵活配置**：敏感度、检测间隔、监控模式等可自定义

### 检测模式
1. **全屏模式**：检测整个屏幕内容
2. **活动窗口模式**：仅检测当前活动窗口
3. **混合模式**（推荐）：活动窗口 70% + 全屏 30% 加权检测

### 分类标签
- `porn`：色情内容
- `hentai`：动漫色情
- `sexy`：性感内容
- `neutral`：中性内容
- `drawings`：普通绘画

---

## 🚀 快速开始

### 系统要求
- **操作系统**：Windows 10/11（64位）
- **Python 版本**：3.8 或更高
- **内存**：建议 4GB 以上
- **磁盘空间**：至少 1GB（用于模型和数据）
- **网络**：首次运行需要下载模型（343MB）

### 安装步骤

#### 1. 克隆或下载项目
```bash
git clone https://github.com/your-repo/nsfw-content-engagement-tracker.git
cd nsfw-content-engagement-tracker
```

#### 2. 安装依赖
```bash
pip install -r requirements.txt
```

**依赖列表**：
```
transformers>=4.30.0    # AI 模型框架
torch>=2.0.0           # PyTorch 深度学习库
pillow>=9.0.0          # 图像处理
pystray>=0.19.0        # 系统托盘
tkinter                # GUI 界面（Python 自带）
sqlite3                # 数据库（Python 自带）
reportlab>=3.6.0       # PDF 导出
```

#### 3. 运行程序
```bash
python main.py
```

**首次运行**：
- 程序会自动下载 AI 模型（约 343MB）
- 下载时间取决于网络速度（通常 2-5 分钟）
- 模型会缓存到 `models/` 目录，后续运行无需重新下载

---

## 📖 使用说明

### 主界面操作

#### 1. 状态面板
- **圆形指示器**：绿色（健康）/ 红色（检测到色图）
- **监控状态**：显示当前是否正在监控
- **最后检测时间**：显示最近一次检测的时间
- **分数显示**：色图指数和健康指数

#### 2. 戒色模式
- **戒色天数**：显示当前戒色周期的天数
- **开始戒色**：点击绿色按钮开始新的戒色周期
- **开冲按钮**：记录破戒并结束当前周期
- **查看历史**：查看所有戒色周期的历史记录

#### 3. 统计卡片
- **今日统计**：点击查看今日详细分析
- **查看统计**：点击查看总体统计数据

#### 4. 控制按钮
- **开始监控**：启动实时监控
- **停止监控**：停止监控
- **最小化**：最小化到系统托盘
- **设置**：打开设置窗口

### 系统托盘操作
- **双击图标**：显示/隐藏主窗口
- **右键菜单**：
  - 显示窗口
  - 开始/停止监控
  - 设置
  - 退出程序

### 设置选项

#### 基本设置
- **敏感度**：0.0-1.0，默认 0.45（越低越敏感）
- **检测间隔**：1-60 秒，默认 3 秒
- **监控模式**：全屏/活动窗口/混合模式

#### 高级设置
- **启用弹窗警告**：检测到色图时是否弹窗
- **警告冷却时间**：两次弹窗之间的最小间隔（秒）
- **启动时自动监控**：程序启动后自动开始监控
- **最小化到托盘**：启动时直接最小化到托盘

---

## 🔐 权限说明

本程序需要以下系统权限，**所有权限仅用于本地功能，不涉及网络传输**：

### 必需权限

| 权限 | 用途 | 说明 |
|------|------|------|
| **屏幕截图** | 捕获屏幕内容进行检测 | 使用 `PIL.ImageGrab` 截取屏幕，截图仅在内存中处理，不保存到磁盘 |
| **文件读写** | 保存配置和数据 | 读写 `data/` 目录下的配置文件和数据库文件 |
| **窗口管理** | 获取活动窗口信息 | 使用 Windows API 获取前台窗口位置，用于活动窗口模式 |
| **系统托盘** | 创建托盘图标 | 使用 `pystray` 在系统托盘显示图标，方便后台运行 |

### 可选权限

| 权限 | 用途 | 说明 |
|------|------|------|
| **网络访问** | 首次下载模型 | 仅在首次运行时从 Hugging Face 下载模型，后续运行完全离线 |
| **弹窗通知** | 显示警告对话框 | 检测到色图时弹出警告（可在设置中禁用） |

### 权限使用细节

#### 1. 屏幕截图权限
```python
# 使用 PIL.ImageGrab 截取屏幕
image = ImageGrab.grab()  # 全屏
image = ImageGrab.grab(bbox=(x1, y1, x2, y2))  # 指定区域
```
- **用途**：获取屏幕内容用于 AI 检测
- **频率**：根据设置的检测间隔（默认 3 秒）
- **存储**：截图仅在内存中处理，检测完成后立即释放
- **隐私**：不会保存截图到磁盘，不会上传到网络

#### 2. 文件读写权限
```python
# 配置文件：data/config.json
# 数据库文件：data/tracker.db
# 模型缓存：models/
```
- **用途**：保存用户设置、检测记录、戒色数据
- **位置**：仅在程序目录下的 `data/` 和 `models/` 文件夹
- **格式**：JSON 配置文件 + SQLite 数据库
- **隐私**：所有数据存储在本地，不会上传

#### 3. 窗口管理权限
```python
# 使用 Windows API 获取活动窗口
hwnd = ctypes.windll.user32.GetForegroundWindow()
ctypes.windll.user32.GetWindowRect(hwnd, ctypes.pointer(rect))
```
- **用途**：在活动窗口模式下获取窗口位置
- **信息**：仅获取窗口坐标，不获取窗口标题或内容
- **隐私**：不记录窗口信息，仅用于截图定位

#### 4. 网络访问权限
```python
# 仅在首次运行时下载模型
from transformers import pipeline
detector = pipeline("image-classification", 
                   model="Falconsai/nsfw_image_detection")
```
- **用途**：从 Hugging Face 下载 AI 模型
- **频率**：仅首次运行时下载一次
- **大小**：约 343MB
- **后续**：模型缓存到本地，后续运行完全离线

---

## 📂 项目结构

```
NSFW-Content-Engagement-Tracker-main/
├── main.py                    # 主入口，核心监控逻辑
├── gui_app.py                 # GUI 界面（Tkinter）
├── nsfw_db.py                 # 数据库管理（SQLite）
├── config_manager.py          # 配置管理（JSON）
├── abstinence_tracker.py      # 戒色追踪模块（v1.1 新增）
├── splash_screen.py           # 启动加载界面（v1.1 新增）
├── startup_manager.py         # 启动管理器（v1.1 新增）
├── async_model_loader.py      # 异步模型加载器（v1.1 新增）
├── pdf_exporter.py            # PDF 导出功能
├── download_progress.py       # 下载进度显示
├── build.py                   # 打包构建脚本
├── icon.ico                   # 程序图标
├── requirements.txt           # Python 依赖列表
├── LICENSE                    # MIT 许可证
├── VERSION.txt                # 版本号（1.1.0）
├── README.md              # 项目说明文档（本文件）
├── .idea/                     # PyCharm 项目配置（可忽略）
├── __pycache__/               # Python 缓存文件（自动生成）
├── data/                      # 数据目录（运行时自动创建）
│   ├── config.json            # 用户配置文件
│   └── tracker.db             # SQLite 数据库（统一存储）
└── models/                    # AI 模型缓存（首次运行自动下载）
    ├── .locks/                # 模型下载锁文件
    └── models--Falconsai--nsfw_image_detection/
        └── snapshots/         # 模型文件（约 343MB）
```

**核心文件说明**：

| 文件 | 大小 | 说明 |
|------|------|------|
| `main.py` | ~30KB | 主程序入口，包含监控循环和 AI 检测逻辑 |
| `gui_app.py` | ~50KB | GUI 界面，优化风格设计 |
| `nsfw_db.py` | ~10KB | 数据库操作，管理检测记录和统计 |
| `abstinence_tracker.py` | ~8KB | 戒色追踪功能，记录戒色周期 |
| `splash_screen.py` | ~12KB | 启动加载界面，显示进度 |
| `startup_manager.py` | ~15KB | 启动流程管理，异步加载模型 |
| `config_manager.py` | ~5KB | 配置文件读写 |
| `data/tracker.db` | 动态 | SQLite 数据库，存储所有数据 |
| `models/` | ~343MB | AI 模型文件（首次运行下载） |

---

## 🛠️ 技术实现

### 核心技术栈

| 技术 | 版本 | 用途 |
|------|------|------|
| **Python** | 3.8+ | 主要编程语言 |
| **Transformers** | 4.30.0+ | AI 模型框架 |
| **PyTorch** | 2.0.0+ | 深度学习推理 |
| **Tkinter** | 内置 | GUI 界面 |
| **SQLite** | 内置 | 本地数据库 |
| **Pillow** | 9.0.0+ | 图像处理 |
| **pystray** | 0.19.0+ | 系统托盘 |
| **reportlab** | 3.6.0+ | PDF 生成 |

### 实现逻辑

#### 1. 启动流程
```
用户启动程序
    ↓
显示 Splash Screen（启动界面）
    ↓
后台线程：加载配置 → 初始化数据库 → 下载/加载 AI 模型
    ↓
显示主界面（GUI）
    ↓
自动开始监控（可配置）
```

#### 2. 监控循环
```
while 监控运行中:
    1. 根据模式截取屏幕
       - 全屏模式：ImageGrab.grab()
       - 活动窗口：获取窗口坐标 → ImageGrab.grab(bbox)
       - 混合模式：同时截取两者
    
    2. 图像预处理
       - 调整大小（保持 600-2048px）
       - 格式转换（RGB）
    
    3. AI 模型推理
       - 输入：PIL Image
       - 输出：5 个分类的置信度
         * porn, hentai, sexy, neutral, drawings
    
    4. 结果处理
       - 计算 NSFW 总分（porn + hentai + sexy）
       - 计算 Safe 总分（neutral + drawings）
       - 混合模式：加权合并（活动窗口 70% + 全屏 30%）
    
    5. 判断和响应
       - 如果 NSFW 分数 > 阈值：
         * 记录到数据库
         * 更新 GUI 状态
         * 增加戒色追踪计数
         * 显示警告（可选）
       - 否则：记录为健康内容
    
    6. 等待下一次检测（默认 3 秒）
```

#### 3. AI 模型工作原理
```
输入图像（PIL Image）
    ↓
预处理（Transformers 自动）
    - 调整大小到模型输入尺寸
    - 归一化像素值
    - 转换为 Tensor
    ↓
卷积神经网络（CNN）推理
    - 特征提取
    - 分类预测
    ↓
输出 5 个分类的置信度
    [
        {"label": "neutral", "score": 0.85},
        {"label": "drawings", "score": 0.10},
        {"label": "sexy", "score": 0.03},
        {"label": "porn", "score": 0.01},
        {"label": "hentai", "score": 0.01}
    ]
```

#### 4. 数据存储结构

**检测记录表（detection_records）**：
```sql
CREATE TABLE detection_records (
    id INTEGER PRIMARY KEY,
    timestamp DATETIME,           -- 检测时间
    nsfw_score REAL,              -- NSFW 总分
    safe_score REAL,              -- 安全总分
    is_nsfw INTEGER,              -- 是否为 NSFW（1/0）
    porn_score REAL,              -- porn 分数
    hentai_score REAL,            -- hentai 分数
    sexy_score REAL,              -- sexy 分数
    neutral_score REAL,           -- neutral 分数
    drawing_score REAL,           -- drawing 分数
    details TEXT                  -- 详细信息（JSON）
);
```

**戒色记录表（abstinence_records）**：
```sql
CREATE TABLE abstinence_records (
    id INTEGER PRIMARY KEY,
    start_date TEXT,              -- 开始时间
    end_date TEXT,                -- 结束时间
    days_lasted INTEGER,          -- 坚持天数
    nsfw_count INTEGER,           -- 色图检测次数
    status TEXT,                  -- 状态（active/relapsed/completed）
    notes TEXT                    -- 备注
);
```

#### 5. 混合检测模式算法
```python
# 1. 分别检测活动窗口和全屏
active_window_image = capture_active_window()
full_screen_image = capture_screen()

result_active = detect_nsfw(active_window_image)
result_full = detect_nsfw(full_screen_image)

# 2. 加权合并（活动窗口权重更高）
nsfw_active = result_active['nsfw']  # 例如：0.8
nsfw_full = result_full['nsfw']      # 例如：0.3

nsfw_weighted = nsfw_active * 0.7 + nsfw_full * 0.3
# 结果：0.8 * 0.7 + 0.3 * 0.3 = 0.56 + 0.09 = 0.65

# 3. 与阈值比较
if nsfw_weighted > sensitivity:  # 默认 0.45
    trigger_alert()
```

**优势**：
- 重点关注用户正在查看的窗口（70%）
- 同时兼顾全屏内容（30%）
- 减少误报，提高准确率

---

## 🔧 配置文件

配置文件位置：`data/config.json`

```json
{
    "sensitivity": 0.45,              // 敏感度（0.0-1.0，越低越敏感）
    "check_interval": 3,              // 检测间隔（秒）
    "monitor_mode": "hybrid",         // 监控模式（full_screen/active_window/hybrid）
    "alert_text": "🔥 发现色图！",    // 警告文本
    "start_on_launch": false,         // 开机自启动
    "auto_start_monitoring": true,    // 启动后自动监控
    "minimize_to_tray": true,         // 启动时最小化到托盘
    "hide_console_on_start": true,    // 隐藏控制台窗口
    "alert_cooldown": 60,             // 警告冷却时间（秒）
    "enable_popup": false,            // 启用弹窗警告
    "share_reminder_threshold": 0.8   // 分享提醒阈值
}
```

---

## 📊 数据统计

程序提供多维度的数据统计：

### 1. 总体统计
- 总检测次数
- 色图检测次数
- 健康内容次数
- 最高 NSFW 分数
- 平均 NSFW 分数

### 2. 今日统计
- 今日总检测次数
- 今日色图次数
- 今日健康次数
- 每小时分布图

### 3. 每日分析
- 指定日期的详细数据
- 每小时检测分布
- 危险时段分析
- 趋势图表

### 4. 戒色统计
- 当前戒色天数
- 历史最佳记录
- 平均坚持天数
- 总破戒次数
- 本周期色图检测次数

---

## 🏗️ 构建可执行文件

使用 PyInstaller 打包为独立的 `.exe` 文件：

```bash
# 安装 PyInstaller
pip install pyinstaller

# 运行构建脚本
python build.py
```

构建完成后，可执行文件位于 `dist/` 目录。

---

## ❓ 常见问题

### Q1: 首次运行为什么要下载模型？
**A**: 程序使用 Hugging Face 的 AI 模型进行检测，首次运行需要从互联网下载模型文件（343MB）。下载完成后会缓存到本地，后续运行无需重新下载。

### Q2: 模型下载很慢怎么办？
**A**: 可以安装加速包：
```bash
pip install huggingface_hub[hf_xet]
```
或者使用国内镜像源。

### Q3: 检测准确率如何？
**A**: 使用的 Falconsai/nsfw_image_detection 模型在公开数据集上准确率约 90%+。实际使用中可能因图像质量、内容类型等因素有所差异。

### Q4: 会不会误报？
**A**: 可能会有少量误报。建议：
- 调整敏感度（降低阈值提高敏感度，升高阈值降低误报）
- 使用混合检测模式（更准确）
- 关闭弹窗警告，仅记录日志

### Q5: 数据存储在哪里？
**A**: 所有数据存储在程序目录的 `data/` 文件夹：
- `data/config.json`：配置文件
- `data/tracker.db`：SQLite 数据库（包含所有检测记录和戒色数据）

### Q6: 如何删除历史数据？
**A**: 直接删除 `data/tracker.db` 文件即可。程序会在下次启动时自动创建新的数据库。

### Q7: 程序占用多少资源？
**A**: 
- **内存**：约 500MB-1GB（主要是 AI 模型）
- **CPU**：检测时占用 10-30%（取决于 CPU 性能）
- **磁盘**：约 500MB（模型 343MB + 数据）

### Q8: 可以在后台运行吗？
**A**: 可以。启用"最小化到托盘"选项，程序会在后台运行，不影响其他工作。

---

## 🤝 贡献指南

欢迎提交 Issue 和 Pull Request！

### 贡献方式
1. Fork 本项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 提交 Pull Request

### 开发环境
```bash
# 克隆项目
git clone https://github.com/your-repo/nsfw-content-engagement-tracker.git

# 安装开发依赖
pip install -r requirements.txt

# 运行测试
python main.py
```

---

## 📄 许可证

本项目采用 [MIT 许可证](LICENSE)。

```
MIT License

Copyright (c) 2024 NSFW Content Engagement Tracker

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

---

## ⚠️ 免责声明

1. **使用目的**：本软件仅供个人学习、研究和自我管理使用。
2. **使用风险**：使用本软件的风险由用户自行承担。
3. **准确性**：AI 检测结果仅供参考，不保证 100% 准确。
4. **隐私保护**：虽然程序完全本地运行，但用户仍需妥善保管数据文件。
5. **法律责任**：开发者不对因使用本软件而产生的任何直接或间接损失负责。
6. **合法使用**：请确保在您所在地区合法使用本软件。

---

## 📞 联系方式

- **Issues**：[GitHub Issues](https://github.com/your-repo/nsfw-content-engagement-tracker/issues)
- **Discussions**：[GitHub Discussions](https://github.com/your-repo/nsfw-content-engagement-tracker/discussions)

---

## 🙏 致谢

- [Hugging Face](https://huggingface.co/) - 提供 AI 模型托管
- [Falconsai](https://huggingface.co/Falconsai) - NSFW 检测模型
- [PyTorch](https://pytorch.org/) - 深度学习框架
- [Transformers](https://github.com/huggingface/transformers) - 模型推理库

---

## 📝 更新日志

### v1.1.0 (2024-11-19)
- ✨ 新增戒色追踪系统
- 🚀 优化启动流程，添加 Splash Screen
- 🎨 全新的卡片风格界面
- 🔧 混合检测模式（活动窗口 + 全屏）
- 📊 今日统计卡片
- 🐛 修复多个已知问题

### v1.0.0 (2024-11-01)
- 🎉 首次发布
- 🔍 实时屏幕监控
- 📊 统计分析功能
- 📈 PDF 报告导出
- 🎯 系统托盘集成

---

**注意**：首次运行将自动下载 AI 模型（约 343MB），请确保网络连接正常。

**隐私保证**：所有数据处理均在本地完成，不会上传任何信息到互联网！
