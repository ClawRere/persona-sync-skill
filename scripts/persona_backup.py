#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Persona 版本备份脚本
每天自动创建 git tag 备份，支持恢复到最近30天的任意版本
"""
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

def run_cmd(cmd, cwd=None, check=True):
    result = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True)
    if check and result.returncode != 0:
        print(f"Error: {result.stderr}")
        return None
    return result.stdout.strip()

def create_daily_backup(workspace_path):
    """创建每日版本备份（git tag）"""
    today = datetime.now().strftime("%Y-%m-%d")
    tag_name = f"backup-{today}"
    
    # 创建 tag
    result = run_cmd(f'git tag -f "{tag_name}"', cwd=workspace_path)
    if result is None:
        print(f"Failed to create tag {tag_name}")
        return False
    
    # 推送 tag
    result = run_cmd('git push -f persona --tags', cwd=workspace_path)
    if result is None:
        print("Failed to push tags")
        return False
    
    print(f"Created backup tag: {tag_name}")
    return True

def cleanup_old_backups(workspace_path, keep_days=30):
    """清理超过 keep_days 天的旧备份"""
    cutoff = datetime.now() - timedelta(days=keep_days)
    
    # 获取所有 backup-* tags
    output = run_cmd('git tag -l "backup-*"', cwd=workspace_path, check=False)
    if not output:
        return
    
    tags = output.split('\n')
    deleted = 0
    
    for tag in tags:
        if not tag.startswith('backup-'):
            continue
        try:
            date_str = tag.replace('backup-', '')
            tag_date = datetime.strptime(date_str, '%Y-%m-%d')
            if tag_date < cutoff:
                run_cmd(f'git tag -d "{tag}"', cwd=workspace_path, check=False)
                run_cmd(f'git push persona --delete "{tag}"', cwd=workspace_path, check=False)
                deleted += 1
        except ValueError:
            continue
    
    print(f"Cleaned up {deleted} old backup tags")

def list_backups(workspace_path):
    """列出所有可用备份"""
    output = run_cmd('git tag -l "backup-*" --sort=-creatordate', cwd=workspace_path, check=False)
    if not output:
        print("No backups found")
        return []
    
    tags = [t for t in output.split('\n') if t]
    print(f"\nAvailable backups ({len(tags)} total):")
    for i, tag in enumerate(tags[:30], 1):
        date_str = tag.replace('backup-', '')
        print(f"  {i}. {date_str}")
    
    if len(tags) > 30:
        print(f"  ... and {len(tags)-30} more")
    
    return tags

def restore_backup(workspace_path, date_str, output_dir=None):
    """恢复到指定日期的备份"""
    tag_name = f"backup-{date_str}"
    
    # 检查 tag 是否存在
    result = run_cmd(f'git tag -l "{tag_name}"', cwd=workspace_path)
    if not result:
        print(f"Backup not found: {date_str}")
        return False
    
    # 获取该 tag 的 commit
    commit = run_cmd(f'git rev-list -n 1 "{tag_name}"', cwd=workspace_path)
    if not commit:
        print(f"Failed to get commit for {tag_name}")
        return False
    
    # 创建恢复目录
    if output_dir is None:
        output_dir = Path(workspace_path).parent / f"persona_restore_{date_str}"
    else:
        output_dir = Path(output_dir)
    
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # 导出该 commit 的内容
    result = run_cmd(f'git archive "{commit}" | tar -x -C "{output_dir}"', cwd=workspace_path)
    if result is None:
        print("Failed to extract backup")
        return False
    
    print(f"Restored backup to: {output_dir}")
    return True

def main():
    import argparse
    parser = argparse.ArgumentParser(description='Persona backup management')
    parser.add_argument('--workspace', default=str(Path.home() / '.qclaw' / 'workspace'),
                       help='Workspace path')
    parser.add_argument('--action', choices=['backup', 'list', 'restore', 'cleanup'],
                       default='backup', help='Action to perform')
    parser.add_argument('--date', help='Date to restore (YYYY-MM-DD)')
    parser.add_argument('--output', help='Output directory for restore')
    parser.add_argument('--keep-days', type=int, default=30,
                       help='Number of days to keep backups')
    
    args = parser.parse_args()
    
    if args.action == 'backup':
        create_daily_backup(args.workspace)
        cleanup_old_backups(args.workspace, args.keep_days)
    elif args.action == 'list':
        list_backups(args.workspace)
    elif args.action == 'restore':
        if not args.date:
            print("Please specify --date YYYY-MM-DD")
            sys.exit(1)
        restore_backup(args.workspace, args.date, args.output)
    elif args.action == 'cleanup':
        cleanup_old_backups(args.workspace, args.keep_days)

if __name__ == '__main__':
    main()
