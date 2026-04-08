# persona-sync

> AI Agent 人格云端备份 & 多端融合 Skill for OpenClaw

## 功能

1. **人格云端备份** — 将本机人格同步到 GitHub persona 仓库，每日自动备份
2. **多端人格融合** — 将多台设备的 agent 人格记忆（技能/流程/知识）进行智能合并

## 安装

### 方式一：直接从 SkillHub 安装（推荐）

```
SkillHub → 搜索 persona-sync → 一键安装
```

### 方式二：手动安装

1. 下载 `.skill` 包
2. 放入 skills 目录

## 快速开始

### Step 1：创建配置文件

```bash
# 复制配置模板
cp references/config_template.yaml ~/.qclaw/workspace/persona_sync_config.yaml

# 编辑配置，填入你的 GitHub token 和仓库地址
vim ~/.qclaw/workspace/persona_sync_config.yaml
```

配置文件示例：

```yaml
repo_url: "https://github.com/YOUR_NAME/agent-persona.git"
github_token: "ghp_xxxxxxxxxxxxxxxxxxxx"
branch: "master"
memory_days: 14
```

⚠️ **安全提示**：`persona_sync_config.yaml` 包含 token，务必加入 `.gitignore`！

### Step 2：备份人格到 GitHub

```bash
python -X utf8 scripts/sync_to_github.py
```

### Step 3：多端融合（可选）

```bash
python -X utf8 scripts/fusion.py \
  --sources "D:/path/device-A" "D:/path/device-B" \
  --primary "device-A" \
  --output "./fused_output"
```

## 同步的人格文件

| 本地 | → GitHub |
|------|---------|
| SOUL.md | .claude/rules/02-SOUL.md |
| IDENTITY.md | .claude/rules/01-IDENTITY.md |
| USER.md | .claude/rules/03-USER.md |
| MEMORY.md | .claude/rules/04-MEMORY.md |
| AGENTS.md | CLAUDE.md |
| TOOLS.md | .claude/rules/05-TOOLS.md |
| HEARTBEAT.md | HEARTBEAT.md |

## 融合规则

- ✅ **融合**：技能列表、记忆文件、学习记录、工具配置
- ❌ **不融合**：IDENTITY.md、SOUL.md、AGENTS.md（由用户手动选择主人格）

## 文件结构

```
persona-sync/
├── SKILL.md                      # Skill 核心定义
├── references/
│   └── config_template.yaml      # 配置文件模板
└── scripts/
    ├── sync_to_github.py         # 人格同步脚本
    └── fusion.py                 # 多端融合脚本
```

## 定时自动备份

配合 OpenClaw cron 定时任务，每日自动执行：

```
0 4 * * * python -X utf8 scripts/sync_to_github.py
```

## License

MIT
