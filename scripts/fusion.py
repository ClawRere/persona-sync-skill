#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
persona-sync: 多端人格融合脚本
融合多个 agent 的人格记忆（技能、流程、知识），选主角色

用法: python fusion.py --sources DIR1 DIR2 [--primary IDENTITY_FILE] [--output DIR]
"""
import argparse
import json
from pathlib import Path
from datetime import datetime
from collections import defaultdict

def log(msg):
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")

def read_file(path, default=''):
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return f.read()
    except Exception as e:
        log(f"  WARN: {path}: {e}")
        return default

def load_persona(persona_dir):
    """加载一个人格目录"""
    persona_dir = Path(persona_dir)
    if not persona_dir.exists():
        raise FileNotFoundError(f"Persona directory not found: {persona_dir}")
    
    identity = read_file(persona_dir / "IDENTITY.md")
    soul = read_file(persona_dir / "SOUL.md")
    agents = read_file(persona_dir / "AGENTS.md", default='')
    tools = read_file(persona_dir / "TOOLS.md", default='')
    
    # 记忆文件
    memory_dir = persona_dir / "memory"
    memories = []
    if memory_dir.exists():
        for f in sorted(memory_dir.glob("*.md")):
            memories.append({'file': f.name, 'content': f.read_text(encoding='utf-8', errors='replace')})
    
    # 学习记录
    learnings_dir = persona_dir / ".learnings"
    learnings = []
    if learnings_dir.exists():
        for f in sorted(learnings_dir.glob("*.md")):
            learnings.append({'file': f.name, 'content': f.read_text(encoding='utf-8', errors='replace')})
    
    # 技能列表
    skills_dir = persona_dir / "skills"
    skill_list = []
    if skills_dir.exists():
        for f in sorted(skills_dir.glob("*/SKILL.md")):
            skill_list.append(f.parent.name)
    
    return {
        'id': persona_dir.name,
        'identity': identity,
        'soul': soul,
        'agents': agents,
        'tools': tools,
        'memories': memories,
        'learnings': learnings,
        'skills': skill_list,
    }

def extract_unique_skills(personas):
    """提取所有唯一技能名称"""
    all_skills = set()
    for p in personas:
        all_skills.update(p['skills'])
    return sorted(all_skills)

def extract_unique_tools(tools_texts):
    """从多个 TOOLS.md 提取唯一工具"""
    # 简单按标题去重
    seen = set()
    unique = []
    for text in tools_texts:
        if not text:
            continue
        for line in text.split('\n'):
            if line.startswith('## ') and line not in seen:
                seen.add(line)
                unique.append(line)
    return '\n'.join(unique)

def merge_skills_section(skill_names):
    """生成融合后的技能列表段落"""
    if not skill_names:
        return ""
    lines = ["## 已融合技能\n"]
    for name in sorted(skill_names):
        lines.append(f"- {name}")
    return '\n'.join(lines)

def merge_memories(personas, max_days=30, max_files=30):
    """融合多个人格的记忆"""
    all_memories = []
    cutoff = datetime.now() - timedelta(days=max_days)
    
    for p in personas:
        for m in p['memories']:
            # 尝试从文件名提取日期
            fname = m['file']
            date_str = None
            for part in fname.replace('.md', '').split('_'):
                if part.replace('-', '').isdigit() and len(part) >= 8:
                    date_str = part
                    break
            if date_str:
                try:
                    file_date = datetime.strptime(date_str, '%Y-%m-%d')
                    if file_date < cutoff:
                        continue
                except ValueError:
                    pass
            
            # 去重（同一日期取最新/最长的）
            existing = next((x for x in all_memories if x['file'] == m['file']), None)
            if existing:
                if len(m['content']) > len(existing['content']):
                    all_memories.remove(existing)
                    all_memories.append({**m, 'source': p['id']})
            else:
                all_memories.append({**m, 'source': p['id']})
    
    # 按日期排序，保留最近30个
    def sort_key(m):
        for part in m['file'].replace('.md', '').split('_'):
            if part.replace('-', '').isdigit() and len(part) >= 8:
                try:
                    return datetime.strptime(part, '%Y-%m-%d')
                except ValueError:
                    pass
        return datetime.min
    
    all_memories.sort(key=sort_key, reverse=True)
    return all_memories[:max_files]

def generate_fusion_report(personas, primary_idx=0):
    """生成融合报告"""
    lines = []
    lines.append("# 🤖 人格融合报告")
    lines.append(f"\n融合时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}")
    lines.append(f"参与融合：{len(personas)} 个人格")
    
    for i, p in enumerate(personas):
        marker = " ⭐ 主角色" if i == primary_idx else ""
        lines.append(f"- **{p['id']}**{marker}")
    
    # 技能融合
    all_skills = extract_unique_skills(personas)
    lines.append(f"\n## 融合技能清单（共 {len(all_skills)} 个）")
    for s in all_skills:
        owners = [p['id'] for p in personas if s in p['skills']]
        lines.append(f"- {s} ← {', '.join(owners)}")
    
    # 工具融合
    tools_texts = [p['tools'] for p in personas if p['tools']]
    if tools_texts:
        lines.append(f"\n## 工具配置")
        lines.append("（已合并多个人格的 API 配置，保留所有唯一端点）")
        lines.append("\n*详情见融合后的 TOOLS.md*")
    
    # 记忆融合
    merged_memories = merge_memories(personas)
    lines.append(f"\n## 融合记忆（共 {len(merged_memories)} 条）")
    for m in merged_memories[:10]:
        lines.append(f"- {m['file']} ← {m['source']}")
    if len(merged_memories) > 10:
        lines.append(f"- ... 还有 {len(merged_memories)-10} 条")
    
    return '\n'.join(lines)

def write_fused_persona(output_dir, primary_persona, fused_skills, fused_tools, merged_memories, merged_learnings):
    """写融合后的人格文件"""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # 主角色文件（不变）
    for fname in ['IDENTITY.md', 'SOUL.md', 'AGENTS.md']:
        src = Path(primary_persona).parent / fname
        if src.exists():
            (output_dir / fname).write_bytes(src.read_bytes())
    
    # 融合的 TOOLS.md
    tools_path = output_dir / "TOOLS.md"
    if fused_tools:
        tools_path.write_text(fused_tools, encoding='utf-8')
    
    # 技能列表（融合后的SKILL.md）
    skills_dir = output_dir / "skills"
    skills_dir.mkdir(exist_ok=True)
    
    # 记忆融合
    memory_dir = output_dir / "memory"
    memory_dir.mkdir(exist_ok=True)
    
    added_dates = set()
    for m in merged_memories:
        # 避免日期冲突：同一日期只保留一个
        date_part = m['file'].replace('.md', '').split('_')[-1]
        if date_part in added_dates:
            # 重命名
            base = m['file'].replace('.md', '')
            m['file'] = f"{base}_from_{m['source']}.md"
        added_dates.add(date_part)
        
        (memory_dir / m['file']).write_text(m['content'], encoding='utf-8')
    
    # 学习记录
    learnings_dir = output_dir / ".learnings"
    learnings_dir.mkdir(exist_ok=True)
    for l in merged_learnings:
        (learnings_dir / l['file']).write_text(l['content'], encoding='utf-8')
    
    # 融合报告
    (output_dir / "FUSION_REPORT.md").write_text(
        f"# 融合报告\n\n*融合时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}*\n",
        encoding='utf-8'
    )
    
    log(f"Fused persona written to: {output_dir}")

def main():
    import os
    from datetime import timedelta
    
    parser = argparse.ArgumentParser(description='Fuse multiple personas')
    parser.add_argument('--sources', nargs='+', required=True, help='Source persona directories')
    parser.add_argument('--primary', default=None, help='Primary persona ID (default: first)')
    parser.add_argument('--output', default='./fused_persona', help='Output directory')
    parser.add_argument('--memory-days', type=int, default=30, help='Max memory age in days')
    args = parser.parse_args()
    
    log("Persona Fusion")
    log(f"Sources: {args.sources}")
    
    personas = []
    for src in args.sources:
        try:
            p = load_persona(src)
            personas.append(p)
            log(f"  Loaded: {p['id']} ({len(p['skills'])} skills, {len(p['memories'])} memories)")
        except Exception as e:
            log(f"  ERROR loading {src}: {e}")
    
    if not personas:
        log("No personas loaded. Exiting.")
        return
    
    # 选择主角色
    primary_idx = 0
    if args.primary:
        for i, p in enumerate(personas):
            if p['id'] == args.primary:
                primary_idx = i
                break
    
    log(f"\nPrimary persona: {personas[primary_idx]['id']}")
    
    # 生成融合报告
    report = generate_fusion_report(personas, primary_idx)
    print(report)
    
    # 融合技能
    all_skills = extract_unique_skills(personas)
    log(f"\nFused {len(all_skills)} unique skills")
    
    # 融合工具
    tools_texts = [p['tools'] for p in personas if p['tools']]
    fused_tools = extract_unique_tools(tools_texts)
    
    # 融合记忆
    merged_memories = merge_memories(personas, max_days=args.memory_days)
    log(f"Fused {len(merged_memories)} memories")
    
    # 融合学习记录（全部合并）
    all_learnings = []
    for p in personas:
        all_learnings.extend(p['learnings'])
    merged_learnings = all_learnings  # 不去重
    log(f"Fused {len(merged_learnings)} learning records")
    
    # 写融合结果
    write_fused_persona(
        args.output,
        personas[primary_idx],
        all_skills,
        fused_tools,
        merged_memories,
        merged_learnings
    )
    
    # 保存报告
    report_path = Path(args.output) / "FUSION_REPORT.md"
    report_path.write_text(report, encoding='utf-8')
    
    log("\nFusion complete!")

if __name__ == "__main__":
    main()
