#!/usr/bin/env python3
"""
analyze.py - Extract raw transcripts from video segments via MiMo v2.5
Auto-detects delivery mode (public-host via video_url OR base64 inline).
"""
import os, sys, json, time, base64, subprocess, urllib.parse
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests

ROOT = Path.cwd()
SEGDIR = ROOT / "segments"
RAWDIR = ROOT / "raw_transcripts"
RAWDIR.mkdir(exist_ok=True)
USAGE_LOG = ROOT / "usage.jsonl"

# Load .env
env = {}
env_file = ROOT / ".env"
if not env_file.exists():
    print("ERROR: .env not found", file=sys.stderr)
    sys.exit(1)

for line in env_file.read_text().splitlines():
    if line and not line.startswith("#") and "=" in line:
        k, v = line.split("=", 1)
        env[k.strip()] = v.strip()

BASE = env.get("MIMO_BASE_URL")
KEY = env.get("MIMO_API_KEY")
MODEL = env.get("MIMO_MODEL", "mimo-v2.5")
PUBLIC = env.get("MIMO_PUBLIC_BASE", "")
UPLOAD_CMD = env.get("MIMO_UPLOAD_CMD", "")
CONCURRENCY = int(env.get("MIMO_CONCURRENCY", "8"))
MAX_OUTPUT = 131000  # MiMo v2.5 max output tokens

if not BASE or not KEY:
    print("ERROR: MIMO_BASE_URL and MIMO_API_KEY required in .env", file=sys.stderr)
    sys.exit(1)

# Detect delivery mode
USE_PUBLIC_HOST = bool(PUBLIC and UPLOAD_CMD)
MODE = "public-host" if USE_PUBLIC_HOST else "base64"
print(f"=== MiMo Analysis Mode: {MODE.upper()} ===")
print(f"Concurrency: {CONCURRENCY}")
print()

PROMPT = """你正在为北京大学课程整理课堂回放的**原始资料**。
这是约13分钟的视频片段（相邻片段之间有交叠）。

【严格要求】
- 这一步只做**信息提取**，**不做任何归纳/总结/分级/出题/复习建议**。
- 目标是**信息保真度**：宁可冗余，绝不丢内容。
- 输出纯净的 Markdown，不要任何客套/说明文字/meta注释。
- 看清楚再写，不要捏造视频中没有的内容；听不清就标 `[听不清]`。

【输出结构】（严格按此顺序、字段不可省略；空字段写"无"）

## 视频时段
- 标注开始/结束 PPT 标题或议题，1-2 句话即可
- 主讲人姓名（若画面显示）

## 口述逐句转写 (transcript)
- 把讲师的每一段讲述写成中文段落，能逐字保留就逐字保留
- 包括：举例、强调话术（"这个很重要"/"会考"/"记住"/"注意"等）、口头比喻、口误重复
- 含学生提问及讲师回答（如有）
- 不要省略与不要润色

## 板书 / PPT 内容
- 每张 PPT 或板书逐张转写：标题、要点逐条
- 公式：原样 LaTeX 风格抄录
- 算法伪代码 / 协议消息流：原样照抄
- 表格逐格转写
- 代码片段原样保留
- 图示：用文字详细描述结构、箭头、标注

## 字面术语 (terms)
按出现顺序列出本片段所有专业术语（中英对照、缩写全称）。

## 时间戳索引
每个新主题、PPT 翻页、讲师强调点单独一行：`[mm:ss] 主题/事件`。

## 听不清 / 不确定
逐条列出位置 `[mm:ss]` 与不确定的内容，便于后续校对。
"""

CONTINUE_PROMPT = """上面的输出被截断了。请**严格从上次停下的字符位置继续**输出剩余内容，不要重复已经输出的部分，不要重新开头，不要写"接上文"之类的客套话。直接续写。"""


def post(messages, timeout=1500):
    r = requests.post(
        f"{BASE}/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {KEY}",
            "Content-Type": "application/json",
        },
        json={
            "model": MODEL,
            "messages": messages,
            "max_completion_tokens": MAX_OUTPUT,
        },
        timeout=timeout,
    )
    r.raise_for_status()
    return r.json()


def upload_segment(local_path, relative_path):
    """Upload segment via MIMO_UPLOAD_CMD."""
    cmd = UPLOAD_CMD.replace("{src}", str(local_path)).replace("{dst}", relative_path)
    subprocess.run(cmd, shell=True, check=True, capture_output=True)


def encode_video_base64(video_path):
    """Encode video to base64 (for ≤50MB files)."""
    data = Path(video_path).read_bytes()
    if len(data) > 50 * 1024 * 1024:
        raise ValueError(f"Video {video_path} exceeds 50MB, cannot use base64")
    return base64.b64encode(data).decode('utf-8')


def call_mimo_with_continuation(video_path, lesson_name, chunk_name, max_rounds=4):
    """Call MiMo with video. Auto-detects delivery mode."""
    
    if USE_PUBLIC_HOST:
        # Public-host mode: upload then send video_url
        relative_path = f"{lesson_name}/{chunk_name}"
        upload_segment(video_path, relative_path)
        video_url = f"{PUBLIC}/{urllib.parse.quote(relative_path)}"
        
        user_content = [
            {"type": "video_url",
             "video_url": {"url": video_url},
             "fps": 1,
             "media_resolution": "default"},
            {"type": "text", "text": PROMPT},
        ]
    else:
        # Base64 mode: encode inline
        video_b64 = encode_video_base64(video_path)
        user_content = [
            {"type": "video_url",
             "video_url": {"url": f"data:video/mp4;base64,{video_b64}"}},
            {"type": "text", "text": PROMPT},
        ]
    
    messages = [
        {"role": "system",
         "content": "You are MiMo, a multimodal AI assistant. Always reply in Chinese Markdown."},
        {"role": "user", "content": user_content},
    ]

    parts = []
    usages = []
    finish = None
    for rnd in range(max_rounds):
        data = post(messages)
        choice = data["choices"][0]
        content = choice["message"]["content"] or ""
        finish = choice.get("finish_reason")
        usage = data.get("usage", {})
        usages.append(usage)
        parts.append(content)

        if finish != "length":
            break

        # Continue: feed back assistant content + ask to continue
        messages.append({"role": "assistant", "content": content})
        messages.append({"role": "user", "content": CONTINUE_PROMPT})

    return "".join(parts), finish, usages


def process_chunk(lesson_name, chunk_path):
    chunk_name = chunk_path.name
    out_path = RAWDIR / lesson_name / f"{chunk_path.stem}.md"
    meta_path = RAWDIR / lesson_name / f"{chunk_path.stem}.meta.json"
    
    if out_path.exists() and out_path.stat().st_size > 500 and meta_path.exists():
        return f"SKIP {lesson_name}/{chunk_name}"
    
    out_path.parent.mkdir(parents=True, exist_ok=True)

    t0 = time.time()
    last_err = None
    for attempt in range(3):
        try:
            content, finish, usages = call_mimo_with_continuation(
                chunk_path, lesson_name, chunk_name
            )
            break
        except Exception as e:
            last_err = e
            print(f"  retry {attempt+1}/3 for {chunk_name}: {e}", flush=True)
            time.sleep(20 * (attempt + 1))
    else:
        return f"FAIL {lesson_name}/{chunk_name}: {last_err}"

    out_path.write_text(content)
    meta = {
        "ts": time.time(),
        "lesson": lesson_name,
        "chunk": chunk_name,
        "elapsed": time.time() - t0,
        "delivery_mode": MODE,
        "finish_reason": finish,
        "rounds": len(usages),
        "usages": usages,
    }
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2))
    with USAGE_LOG.open("a") as f:
        f.write(json.dumps(meta, ensure_ascii=False) + "\n")
    
    return (f"OK   {lesson_name}/{chunk_name}  rounds={len(usages)}  "
            f"elapsed={time.time()-t0:.1f}s  out={len(content)}chars  finish={finish}")


def main():
    tasks = []
    for lesson_dir in sorted(SEGDIR.iterdir()):
        if not lesson_dir.is_dir():
            continue
        for chunk in sorted(lesson_dir.glob("*.mp4")):
            tasks.append((lesson_dir.name, chunk))

    print(f"Total chunks: {len(tasks)}")
    print()
    
    done = 0
    with ThreadPoolExecutor(max_workers=CONCURRENCY) as ex:
        futs = {ex.submit(process_chunk, l, c): (l, c) for l, c in tasks}
        for fut in as_completed(futs):
            done += 1
            try:
                msg = fut.result()
            except Exception as e:
                msg = f"EXC  {futs[fut]}: {e}"
            print(f"[{done}/{len(tasks)}] {msg}", flush=True)


if __name__ == "__main__":
    main()
