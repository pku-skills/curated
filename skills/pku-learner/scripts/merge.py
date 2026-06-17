#!/usr/bin/env python3
"""
merge.py - Merge per-chunk transcripts into per-lesson files
"""
from pathlib import Path

RAW = Path("raw_transcripts")
OUT = Path("merged_transcripts")
OUT.mkdir(exist_ok=True)

lessons = sorted([d for d in RAW.iterdir() if d.is_dir()])
for lesson_dir in lessons:
    lesson_name = lesson_dir.name
    parts = sorted(lesson_dir.glob("*.md"))
    
    merged = []
    merged.append(f"# {lesson_name}\n")
    merged.append(f"共 {len(parts)} 段（有交叠）\n\n")
    
    for i, part in enumerate(parts):
        content = part.read_text(encoding="utf-8").strip()
        if not content or content == "无法提取内容" or len(content) < 100:
            continue  # Skip empty classroom / very short chunks
        
        merged.append(f"---\n## 第{i}段 ({part.stem.split('_')[-1]})\n\n")
        merged.append(content)
        merged.append("\n\n")
    
    out_file = OUT / f"{lesson_name}.md"
    out_file.write_text("\n".join(merged), encoding="utf-8")
    size = out_file.stat().st_size
    print(f"{lesson_name}: {len(parts)} parts -> {size//1024}KB")

print(f"\nTotal: {sum(f.stat().st_size for f in OUT.glob('*.md'))//1024}KB in {len(lessons)} files")
