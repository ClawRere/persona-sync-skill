#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
persona-sync: 将本地人格同步到 GitHub
用法: python sync_to_github.py [--config PATH] [--force]
"""
import argparse
import os
import subprocess
import shutil
from pathlib import Path
from datetime import datetime

WORKSPACE = Path(os.environ.get('WORKSPACE_ROOT', Path.home() / '.qclaw' / 'workspace'))
DEFAULT_CONFIG = WORKSPACE / 'persona_sync_config.yaml'

SYNC_MAP = {
    "SOUL.md":       ".claude/rules/02-SOUL.md",
    "IDENTITY.md":   ".claude/rules/01-IDENTITY.md",
    "USER.md":       ".claude/rules/03-USER.md",
    "MEMORY.md":     ".claude/rules/04-MEMORY.md",
    "AGENTS.md":     "CLAUDE.md",
    "TOOLS.md":      ".claude/rules/05-TOOLS.md",
    "HEARTBEAT.md":  "HEARTBEAT.md",
}

def log(msg):
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")

def run_cmd(cmd, cwd=None, check=True):
    result = subprocess.run(
        cmd, shell=True, cwd=cwd or WORKSPACE,
        capture_output=True, text=True,
        encoding='utf-8', errors='replace'
    )
    if result.stdout:
        for line in result.stdout.strip().split('\n'):
            if line.strip():
                log(line)
    if result.stderr:
        for line in result.stderr.strip().split('\n'):
            if line.strip() and 'LF will be replaced' not in line:
                log(line)
    if check and result.returncode != 0:
        log(f"WARNING: command returned code {result.returncode}")
    return result

def load_config(config_path):
    """从 YAML 配置文件加载配置"""
    import yaml
    if not Path(config_path).exists():
        raise FileNotFoundError(f"Config file not found: {config_path}\nPlease create it first. See references/config_template.md")
    with open(config_path, 'r', encoding='utf-8') as f:
        cfg = yaml.safe_load(f)
    return cfg

def ensure_remote(cfg):
    """确保 persona remote 已配置"""
    result = run_cmd("git remote -v", check=False)
    remotes = {}
    for line in result.stdout.strip().split('\n'):
        parts = line.split()
        if len(parts) >= 2:
            remotes[parts[0]] = parts[1]
    
    token = cfg.get('github_token') or os.environ.get('GITHUB_TOKEN', '')
    repo_url = cfg.get('repo_url', '').replace('https://', f'https://{token}@')
    
    if 'persona' in remotes:
        log(f"Remote 'persona' already exists: {remotes['persona']}")
        return
    
    # 添加 remote
    if not token:
        raise ValueError("github_token not found in config or GITHUB_TOKEN env")
    if not repo_url:
        raise ValueError("repo_url not found in config")
    
    run_cmd(f'git remote add persona "{repo_url}"', check=False)
    log(f"Added remote 'persona' -> {cfg['repo_url']}")

def copy_file_retry(src, dst, retries=3):
    """带重试的文件复制（解决 Windows 文件锁问题）"""
    dst_path = WORKSPACE / dst
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    src_path = WORKSPACE / src
    
    if not src_path.exists():
        log(f"  SKIP {src} not found")
        return False
    
    for attempt in range(retries):
        try:
            if dst_path.exists():
                try: dst_path.unlink()
                except (PermissionError, FileNotFoundError): pass
            dst_path.write_bytes(src_path.read_bytes())
            log(f"  OK {src} -> {dst}")
            return True
        except (FileNotFoundError, PermissionError) as e:
            if attempt < retries - 1:
                import time; time.sleep(0.5)
            else:
                log(f"  WARN {src}: {e}")
    return False

def sync_core_files():
    log("\nSyncing core persona files:")
    for src, dst in SYNC_MAP.items():
        copy_file_retry(src, dst)

def sync_memory_files(days=14):
    log(f"\nSyncing memory files (last {days} days):")
    memory_dir = WORKSPACE / "memory"
    target_dir = WORKSPACE / "memory"
    target_dir.mkdir(parents=True, exist_ok=True)
    
    if not memory_dir.exists():
        log("  memory/ not found, skipping")
        return
    
    from datetime import timedelta
    cutoff = datetime.now() - timedelta(days=days)
    synced = 0
    
    for f in memory_dir.glob("*.md"):
        mtime = datetime.fromtimestamp(f.stat().st_mtime)
        if mtime > cutoff:
            dst = target_dir / f.name
            for attempt in range(3):
                try:
                    dst.write_bytes(f.read_bytes())
                    synced += 1
                    break
                except (FileNotFoundError, PermissionError):
                    import time; time.sleep(0.3)
    
    log(f"  Synced {synced} memory files")

def sync_learnings():
    log("\nSyncing learnings:")
    learnings_src = WORKSPACE / ".learnings"
    learnings_dst = WORKSPACE / ".learnings"
    
    if not learnings_src.exists():
        log("  .learnings/ not found, skipping")
        return
    
    learnings_dst.mkdir(parents=True, exist_ok=True)
    synced = 0
    for f in learnings_src.glob("*.md"):
        dst = learnings_dst / f.name
        try:
            dst.write_bytes(f.read_bytes())
            synced += 1
        except Exception as e:
            log(f"  WARN {f.name}: {e}")
    log(f"  Synced {synced} learning files")

def sync_snapshots():
    log("\nSyncing today's snapshot:")
    snapshot_dir = WORKSPACE / "snapshots"
    target_dir = WORKSPACE / "snapshots"
    target_dir.mkdir(parents=True, exist_ok=True)
    
    today = datetime.now().strftime("%Y-%m-%d")
    snapshot_name = f"snapshot_{today}.md"
    src = snapshot_dir / snapshot_name
    dst = target_dir / snapshot_name
    
    if not src.exists():
        log(f"  Today's snapshot not found, generating...")
        result = run_cmd(f'python -X utf8 "{WORKSPACE}/scripts/daily_snapshot.py"', check=False)
        if not src.exists():
            log(f"  Snapshot still not found after generation, skipping")
            return
    
    for attempt in range(3):
        try:
            if dst.exists():
                try: dst.unlink()
                except (PermissionError, FileNotFoundError): pass
            dst.write_bytes(src.read_bytes())
            log(f"  Synced {snapshot_name} ({src.stat().st_size/1024:.1f} KB)")
            return
        except (FileNotFoundError, PermissionError):
            import time; time.sleep(0.5)
    log(f"  WARN Failed to sync {snapshot_name}")

def git_commit_and_push(branch='master', message=None):
    log("\nGit commit...")
    run_cmd("git add -A", check=False)
    
    result = run_cmd("git status --porcelain", check=False)
    if not result.stdout.strip():
        log("No changes, skipping commit")
        return False
    
    msg = message or f"Auto-sync persona: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    run_cmd(f'git commit -m "{msg}"', check=False)
    
    log(f"\nPushing to persona/{branch}...")
    result = run_cmd(f"git push persona {branch}", check=False)
    
    if result.returncode != 0:
        if 'non-fast-forward' in result.stderr or 'rejected' in result.stderr:
            log("Non-fast-forward: force pushing...")
            result = run_cmd(f"git push -f persona {branch}", check=False)
    
    if result.returncode == 0:
        log("Push successful!")
        return True
    else:
        log(f"Push failed: {result.stderr}")
        return False

def main():
    parser = argparse.ArgumentParser(description='Sync persona to GitHub')
    parser.add_argument('--config', default=str(DEFAULT_CONFIG), help='Config file path')
    parser.add_argument('--force', action='store_true', help='Force push')
    parser.add_argument('--message', default=None, help='Commit message')
    args = parser.parse_args()
    
    log("Persona Sync -> GitHub")
    log(f"Workspace: {WORKSPACE}")
    
    try:
        cfg = load_config(args.config)
    except FileNotFoundError as e:
        log(f"ERROR: {e}")
        return
    
    ensure_remote(cfg)
    
    # 设置 Git autocrlf
    run_cmd("git config core.autocrlf input", check=False)
    
    sync_core_files()
    sync_memory_files(cfg.get('memory_days', 14))
    sync_learnings()
    sync_snapshots()
    
    success = git_commit_and_push(
        branch=cfg.get('branch', 'master'),
        message=args.message
    )
    
    if success:
        log("\nPersona sync completed!")
    else:
        log("\nPersona sync completed with warnings (check network/GitHub token)")

if __name__ == "__main__":
    main()
