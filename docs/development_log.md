# LAN-Monitor 开发迭代日志

## Git 版本管理记录

### 仓库信息
- **仓库名称**: lan-monitor（轻量化局域网运维监控系统）
- **主分支**: main
- **总提交数**: 2
- **总文件数**: 45
- **代码总行数**: 3913 行
- **开发工具**: Claude Code (AI 辅助) + Git (版本控制)

---

## 开发阶段迭代记录

### 阶段一：项目骨架搭建（Phase 1）
| 项目 | 内容 |
|---|---|
| **提交哈希** | f77ec26 |
| **提交信息** | feat: 初始化项目 — 轻量化局域网运维监控系统 |
| **完成内容** | Flask 工厂模式入口、扩展初始化、9 张数据库模型、`__init__.py` 包结构 |
| **技术要点** | Flask 应用工厂、Flask-SQLAlchemy ORM、Flask-SocketIO、APScheduler |
| **关联分支** | main |
| **版本标签** | v0.1.0 |

### 阶段二：网络扫描与监控模块（Phase 2-3）
| 项目 | 内容 |
|---|---|
| **提交哈希** | f77ec26（合并提交） |
| **完成内容** | IP 范围扫描（ICMP ping + TCP ping 回退）、TCP 端口检查、HTTP/HTTPS 健康检查、psutil 系统资源采集 |
| **技术要点** | ThreadPoolExecutor 并发扫描、ping3 库、socket 编程、psutil 系统指标 |
| **关联分支** | feature/phase2-scanner |
| **版本标签** | v0.1.0 |

### 阶段三：告警引擎与消息通知（Phase 3）
| 项目 | 内容 |
|---|---|
| **提交哈希** | f77ec26（合并提交） |
| **完成内容** | 告警规则 CRUD、设备离线/服务异常/资源超阈值评估、冷却机制防止告警风暴、邮件通知（smtplib）、Webhook 通知（requests） |
| **技术要点** | 规则引擎模式、冷却窗口算法、SMTP 协议、Webhook HTTP POST |
| **关联分支** | feature/phase3-monitor-alert |
| **版本标签** | v0.2.0 |

### 阶段四：REST API 接口层（Phase 4）
| 项目 | 内容 |
|---|---|
| **提交哈希** | f77ec26（合并提交） |
| **完成内容** | 设备管理 API（CRUD + 扫描触发 + 历史查询）、服务监控 API（CRUD + 手动检查 + 历史查询）、资源 API（当前快照 + 趋势数据）、告警 API（查询 + 确认 + 规则管理）、日志 API（分页查询 + 分类过滤）、设置 API（读写配置 + 邮件/Webhook 测试）、仪表盘概览 API |
| **技术要点** | Flask Blueprint 模块化、RESTful 设计、分页查询、JSON 序列化 |
| **关联分支** | feature/phase4-api |
| **版本标签** | v0.2.0 |

### 阶段五：前端页面与实时推送（Phase 5）
| 项目 | 内容 |
|---|---|
| **提交哈希** | f77ec26（合并提交） |
| **完成内容** | 7 个 Web 页面（仪表盘/设备管理/服务监控/资源监控/告警管理/日志/设置）、Bootstrap 5 响应式布局、Chart.js 图表可视化、Socket.IO WebSocket 实时推送、Toast 告警弹窗 |
| **技术要点** | Bootstrap 5 Grid、Chart.js (Doughnut/Bar/Line)、Socket.IO Client、Vanilla JS Fetch API |
| **关联分支** | feature/phase5-frontend |
| **版本标签** | v1.0.0 |

### 阶段六：系统完善与文档（Phase 6-7）
| 项目 | 内容 |
|---|---|
| **提交哈希** | 9b5cab0 |
| **提交信息** | docs: 添加项目README — 系统架构与技术文档 |
| **完成内容** | 项目 README、系统架构文档、开发迭代日志、Git 版本标签与分支管理、`.gitignore` 配置 |
| **版本标签** | v1.0.0 |

---

## Git 分支策略

```
main                          # 主分支（稳定版本）
├── feature/phase2-scanner    # Phase 2 扫描模块开发分支
├── feature/phase3-monitor-alert  # Phase 3 监控告警开发分支
├── feature/phase4-api        # Phase 4 API 开发分支
└── feature/phase5-frontend   # Phase 5 前端开发分支
```

## 版本里程碑

| 标签 | 版本说明 | 对应阶段 |
|---|---|---|
| v0.1.0 | 项目骨架 + 网络扫描模块 | Phase 1-2 |
| v0.2.0 | 监控告警引擎 + REST API | Phase 3-4 |
| v1.0.0 | 前端页面 + WebSocket + 系统完善 | Phase 5-6 |

---

## Claude Code AI 辅助开发记录

| 阶段 | AI 辅助内容 |
|---|---|
| 架构设计 | 使用 Claude Code 进行系统架构设计、技术选型论证、数据库 Schema 设计 |
| 代码生成 | 使用 Claude Code 生成 Flask 工厂函数、模型定义、API 路由、前端 JS 模块 |
| 代码优化 | 使用 Claude Code 进行语法优化、异常处理完善、代码重构 |
| 问题排查 | 遇到依赖版本兼容性问题（Flask 3.1→3.0.3），通过 Claude Code 分析并修复 |
| 文档生成 | 使用 Claude Code 生成 README、开发日志、API 设计文档 |

---

## Git 命令参考（课程报告用）

```bash
# 查看完整提交历史
git log --oneline --graph --all

# 查看标签
git tag -l -n1

# 查看分支
git branch -a -v

# 查看某次提交的详细变更
git show <commit_hash>

# 查看项目统计
git ls-files | wc -l
```

---

*日志生成时间: 2026-06-18*
*开发工具: Claude Code + Git 2.54.0*
