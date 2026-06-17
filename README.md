# LAN-Monitor 轻量化局域网运维监控系统

网络工程专业课程设计项目 — 选题（9）轻量化运维工具开发

## 项目简介

一款面向局域网环境的轻量化运维监控 Web 应用，支持局域网设备自动发现与状态监测、TCP/HTTP 服务健康检查、监控主机资源采集、告警规则配置与多渠道通知、操作日志记录与审计等功能。

## 技术栈

| 层级 | 技术 |
|---|---|
| 后端框架 | Python 3.8+ / Flask 3.x |
| 实时推送 | Flask-SocketIO (WebSocket) |
| 定时调度 | APScheduler |
| 数据库 | SQLite (WAL 模式) + SQLAlchemy ORM |
| 系统指标 | psutil |
| 网络扫描 | ping3 + socket |
| 前端 | Bootstrap 5 + Chart.js + Vanilla JS |
| AI 辅助开发 | Claude Code |

## 功能模块

### 核心功能
- **设备管理**: IP 范围扫描、设备自动发现、在线/离线状态监测、手动添加设备
- **服务监控**: TCP 端口检查、HTTP/HTTPS 健康检查、自定义检查间隔与超时
- **资源监控**: CPU/内存/磁盘使用率采集、网络 I/O 统计、趋势图表
- **告警管理**: 设备离线/服务异常/资源超阈值告警规则配置、冷却机制防止重复通知
- **日志记录**: 分类操作日志（系统/用户/扫描/告警），支持分页查询

### 拓展功能
- WebSocket 实时推送设备/服务状态变更
- 邮件通知 + Webhook 通知（可接入钉钉/企业微信）
- Chart.js 数据可视化（饼图/柱状图/折线图）
- 响应式前端（适配桌面与移动端）

## 快速开始

```bash
# 1. 创建虚拟环境
python -m venv venv
venv\Scripts\activate   # Windows

# 2. 安装依赖
pip install -r requirements.txt

# 3. 启动应用
python run.py

# 4. 访问 http://localhost:5000
```

## 项目结构

```
lan-monitor/
├── run.py                     # 应用入口
├── requirements.txt           # Python 依赖
├── app/
│   ├── __init__.py            # Flask 工厂函数
│   ├── config.py              # 集中配置
│   ├── extensions.py          # 扩展实例 (db, socketio, scheduler)
│   ├── models.py              # 9 张数据库模型
│   ├── scanner/               # 网络扫描模块
│   │   ├── device_discovery.py    # IP 扫描与设备发现
│   │   ├── port_checker.py        # TCP 端口检查
│   │   └── service_health.py      # HTTP/HTTPS 健康检查
│   ├── monitor/               # 资源采集模块
│   │   └── system_resources.py    # CPU/内存/磁盘采集
│   ├── alert/                 # 告警模块
│   │   ├── engine.py              # 告警规则引擎
│   │   └── notifier.py            # 邮件/Webhook 通知
│   ├── routes/                # 路由与 API
│   │   ├── views.py               # HTML 页面路由
│   │   ├── api_devices.py         # 设备管理 API
│   │   ├── api_services.py        # 服务监控 API
│   │   ├── api_resources.py       # 资源监控 API
│   │   ├── api_alerts.py          # 告警管理 API
│   │   ├── api_logs.py            # 日志查询 API
│   │   ├── api_settings.py        # 系统设置 API
│   │   ├── api_stats.py           # 仪表盘概览 API
│   │   └── socket_events.py       # WebSocket 事件处理
│   ├── tasks/                 # 定时任务
│   │   └── scheduler.py          # 扫描/检查/采集/清理调度
│   ├── templates/             # Jinja2 模板 (7 页面)
│   └── static/                # 静态资源
│       ├── css/style.css
│       └── js/                # 7 个页面级 JS 模块
└── instance/                  # SQLite 数据库文件 (运行后自动生成)
```

## 数据库设计

| 表名 | 说明 | 关键字段 |
|---|---|---|
| devices | 设备清单 | ip_address, mac, status, last_seen |
| device_status_history | 设备状态历史 | device_id, status, response_time_ms |
| services | 监控服务配置 | target_host, target_port, check_type |
| service_check_history | 服务检查历史 | service_id, status, response_time_ms |
| system_resources | 主机资源快照 | cpu%, memory%, disk% |
| alert_rules | 告警规则 | rule_type, threshold_value, cooldown |
| alerts | 告警记录 | alert_type, severity, acknowledged |
| operation_logs | 操作日志 | log_level, category, message |
| settings | 系统设置 | key-value 存储 |

## 开发工具

- **Claude Code**: AI 辅助代码生成、架构设计、Bug 排查与逻辑优化
- **Git**: 版本控制与分支管理，分阶段迭代提交

## 适用场景

- 校园/企业局域网设备存活监测
- 内部服务器服务健康巡检
- 网络运维日常监控与告警
- 小型数据中心资源使用追踪

## 许可证

本项目为网络工程课程设计作品，仅供学习与教学使用。
