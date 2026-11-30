# Persona Sync · Agent 人格同步实验

面向 OpenClaw / QClaw 工作区的人格、记忆同步与多端融合脚本集合，包含 GitHub 推送、版本标签备份和融合逻辑。

**项目状态：实验脚本，存在阻断性缺陷。** 以下说明按当前源码整理，不能直接视为已验证的备份恢复工具。真实工作区使用前应先修复并在副本中验收。

## 目录

| 文件 | 用途 |
| --- | --- |
| [SKILL.md](SKILL.md) | Agent 使用说明与预期流程 |
| [references/config_template.yaml](references/config_template.yaml) | 配置字段示例 |
| [scripts/sync_to_github.py](scripts/sync_to_github.py) | 人格路径映射、提交与远端推送 |
| [scripts/fusion.py](scripts/fusion.py) | 多来源记忆、工具标题与技能名汇总 |
| [scripts/persona_backup.py](scripts/persona_backup.py) | backup 日期标签、列表与归档恢复 |

默认工作区为 `~/.qclaw/workspace`。同步脚本支持通过 `WORKSPACE_ROOT` 指定工作区，通过 `--config` 指定 YAML 配置。备份脚本单独支持 `--workspace`。

## 环境与参数查看

需要 Python 3、Git；同步脚本还需 PyYAML，恢复流程调用 tar。

```bash
git clone https://github.com/ClawRere/persona-sync-skill.git
cd persona-sync-skill
python -m venv .venv
# 激活虚拟环境后
python -m pip install PyYAML
python scripts/sync_to_github.py --help
python scripts/fusion.py --help
python scripts/persona_backup.py --help
```

`--help` 仅查看参数，不会执行同步。这里不建议直接运行自动备份或批量推送命令。

## 同步映射

| 工作区源文件 | 同步目标 |
| --- | --- |
| IDENTITY.md | .claude/rules/01-IDENTITY.md |
| SOUL.md | .claude/rules/02-SOUL.md |
| USER.md | .claude/rules/03-USER.md |
| MEMORY.md | .claude/rules/04-MEMORY.md |
| AGENTS.md | CLAUDE.md |
| TOOLS.md | .claude/rules/05-TOOLS.md |
| HEARTBEAT.md | HEARTBEAT.md |

配置示例中的 `repo_url`、`branch`、`github_token` 对应目标仓库、分支及认证；Token 也可来自 `GITHUB_TOKEN`。真实配置应放在版本控制之外，远端应为专用私有仓库。

## 源码已知问题

- 同步使用 `git add -A`，会暂存工作区内所有未忽略的修改；推送遭拒后会自动强推，并非只有指定 `--force` 才强推。
- `sync_snapshots()` 的源和目标指向同一文件，却先删除目标，再读取源，可能删除原始快照。其依赖的 `daily_snapshot.py` 也未包含在本仓库。
- 远端初始化把 Token 嵌入 remote URL；已有 remote 还会被日志输出，需要先调整认证与日志方式。
- `fusion.py` 在模块级函数中使用未在模块级导入的 `timedelta`；后续写出函数又把字典当成路径对象，当前流程会报错。
- 技能融合目前只汇总名称，未复制实际技能文件；工具融合只保留二级标题，不能保全工具配置正文。
- 同名学习文件可能被覆盖；`include_snapshots` 配置也未用于控制当前同步流程。
- 备份脚本会强制推送标签，并清理过期标签，需先检查保留策略与远端配置。

## 建议使用顺序

先修复上述问题，再用虚构人格文件、临时工作区和专用测试仓库验证路径、冲突、删除、恢复及日志。不要直接把真实个人记忆或凭证交给当前自动推送流程。

本次仅核对源码并补充 README，没有执行同步、融合、备份、恢复或任何强推操作。仓库没有 LICENSE 文件，再分发前请确认授权。
