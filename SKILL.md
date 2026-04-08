---
name: persona-sync
description: 人格云端备份与多端融合。将本地人格同步到 GitHub，或将多个人格记忆进行智能融合。
  触发场景：用户要求"备份人格"、"同步到 GitHub"、"多端融合"、"人格迁移"、"人格合并"、"将记忆同步到云端"。
  不需要触发：日常对话、普通问答。
---

# Persona Sync — 人格云端备份与多端融合

## 核心功能

1. **人格云端备份**：将本机人格文件同步到 GitHub persona 仓库
2. **多端人格融合**：将多台设备的 agent 人格记忆进行智能合并

## 使用前提

首次使用需要创建配置文件 `persona_sync_config.yaml`（见 `references/config_template.yaml`），
配置 GitHub token 和仓库地址。**不要把真实 token 提交到 GitHub**——配置文件应加入 `.gitignore`。

## 功能一：人格云端备份

### 首次配置

```
1. 复制 references/config_template.yaml → ~/.qclaw/workspace/persona_sync_config.yaml
2. 填入 repo_url（仓库地址）和 github_token
3. 仓库需要包含以下结构（首次运行脚本会自动创建对应目录）：
   .claude/rules/
   memory/
   snapshots/
```

### 执行备份

```bash
python -X utf8 scripts/sync_to_github.py
```

脚本会自动完成：
- 生成今日快照（调用 daily_snapshot.py）
- 同步核心人格文件 → `.claude/rules/`（见下方映射表）
- 同步最近14天记忆文件 → `memory/`
- 同步学习记录 → `.learnings/`
- 同步今日快照 → `snapshots/`
- Git commit + push 到 GitHub

**人格文件映射表：**

| 本地文件 | → GitHub 路径 |
|---------|--------------|
| SOUL.md | .claude/rules/02-SOUL.md |
| IDENTITY.md | .claude/rules/01-IDENTITY.md |
| USER.md | .claude/rules/03-USER.md |
| MEMORY.md | .claude/rules/04-MEMORY.md |
| AGENTS.md | CLAUDE.md |
| TOOLS.md | .claude/rules/05-TOOLS.md |
| HEARTBEAT.md | HEARTBEAT.md |

### 推荐：设为每日定时任务

```bash
# 每日 04:00 自动备份（通过 OpenClaw cron）
# 在 OpenClaw 定时任务中配置：
# 执行命令：python -X utf8 scripts/sync_to_github.py
```

---

## 功能二：多端人格融合

### 何时使用

当用户有多台设备、或有多个 agent 实例，想要：
- 合并不同设备学到的新技能/流程
- 整合多个 agent 的知识记忆
- 选一个主人格、保留其他人的能力

### 融合规则

**✅ 融合：**
- 技能列表（skills/）：取并集，所有技能都保留
- 记忆文件（memory/）：按日期去重，同日期保留内容最丰富的版本
- 学习记录（.learnings/）：完全合并，不去重
- 工具配置（TOOLS.md）：按章节去重，保留所有唯一端点

**❌ 不融合：**
- IDENTITY.md（名字、头像、vibe 由用户手动选择）
- SOUL.md（核心人格由用户手动选择）
- AGENTS.md（角色架构由用户手动选择）

### 执行融合

```bash
python -X utf8 scripts/fusion.py \
  --sources "D:/path/to/device-A" "D:/path/to/device-B" \
  --primary "device-A" \
  --output "./fused_output"
```

参数说明：
- `--sources`：多个人格目录（可以是 workspace 根目录或子目录）
- `--primary`：主角色 ID（融合后的 IDENTITY/SOUL/AGENTS 来自此角色）
- `--output`：融合输出目录

融合后查看 `FUSION_REPORT.md` 了解融合详情。

---

## 脚本参数

### sync_to_github.py

| 参数 | 说明 |
|-----|------|
| `--config PATH` | 配置文件路径（默认：`~/.qclaw/workspace/persona_sync_config.yaml`） |
| `--force` | 强制覆盖远程（force push） |
| `--message MSG` | 自定义 commit 消息 |

### fusion.py

| 参数 | 说明 |
|-----|------|
| `--sources DIR [DIR...]` | 源人格目录（至少1个） |
| `--primary ID` | 主角色 ID（默认：第一个） |
| `--output DIR` | 输出目录（默认：`./fused_persona`） |
| `--memory-days N` | 记忆保留天数（默认：30） |

---

---

## 功能三：版本备份与恢复

每日自动创建 git tag 备份，支持恢复到最近30天的任意版本。

### 创建备份

```bash
python -X utf8 scripts/persona_backup.py --action backup
```

这会：
1. 创建 `backup-YYYY-MM-DD` 标签
2. 推送标签到 GitHub
3. 自动清理超过30天的旧备份

### 查看所有备份

```bash
python -X utf8 scripts/persona_backup.py --action list
```

输出示例：
```
Available backups (15 total):
  1. 2026-04-08
  2. 2026-04-07
  3. 2026-04-06
  ...
```

### 恢复到指定版本

```bash
python -X utf8 scripts/persona_backup.py --action restore --date 2026-04-01
```

恢复后的文件会放在 `persona_restore_2026-04-01/` 目录下。

### 手动清理旧备份

```bash
python -X utf8 scripts/persona_backup.py --action cleanup --keep-days 30
```

---

## 完整定时任务配置

推荐在 OpenClaw cron 中配置两个任务：

**任务1：每日人格同步（04:00）**
```
python -X utf8 scripts/sync_to_github.py
```

**任务2：每日版本备份（04:30）**
```
python -X utf8 scripts/persona_backup.py --action backup
```

---

## 安全建议

- `persona_sync_config.yaml` 包含 token，**务必加入 `.gitignore`**
- 推荐使用 GitHub PAT（Personal Access Token），而非密码
- Token 权限：仅需 `repo` 即可
