---
name: pku-learner
description: End-to-end pipeline to crawl, download, transcribe, and turn PKU (course.pku.edu.cn) 课堂实录 lecture recordings into exam review materials using the MiMo multimodal model. This skill must be explicitly invoked by the user via /skill pku-learner command - it will not auto-trigger.
allowed-tools: Bash(agent-browser:*), Bash(ffmpeg:*), Bash(yt-dlp:*), Bash(python3:*)
---

# PKU Course Learner

Automates the full pipeline from PKU course.pku.edu.cn 课堂实录 recordings to exam-ready review materials via MiMo multimodal analysis.

**User provides**: Course name (e.g., "网络和信息安全 陈钟").
**You deliver**: Transcripts + lecture notes + 6-part review pack (知识图谱/概念/公式/考点/辨析/checklist).

## Quick Start

When the user says they want to process a PKU course:

1. **Ask for the course name** if not provided: "Which PKU course? (e.g., '网络和信息安全 陈钟' or '数据结构与算法 张铭')"

2. **Set up workspace** in their repo: `<semester>/<course-slug>/recordings/` (e.g., `26S/infosec/recordings/`)

3. **Run preflight** to check dependencies and guide `.env` setup:
   ```bash
   cd <workspace>/recordings
   /path/to/pku-learner/scripts/check_env.sh
   ```

4. Follow the **8-phase workflow** below, using bundled scripts where deterministic and your judgment where synthesis is needed.

## Workflow Phases

```
Phase 0: Preflight (check_env.sh)
Phase 1: Browser Capture (agent-browser + manual login)
Phase 2: Download (download.sh + yt-dlp)
Phase 3: Segment (segment.sh + ffmpeg)
Phase 4: Treehole Intel (agent-browser search, parallel to 2-3)
Phase 5: Analyze (analyze.py + MiMo API, auto video delivery)
Phase 6: Merge (merge.py)
Phase 7: Synthesize (you read merged + write exam-review/)
```

### Phase 0: Preflight

Run `check_env.sh` in the workspace. It verifies:
- Tools: ffmpeg, ffprobe, yt-dlp, curl, jq, python3, rsync, agent-browser
- Python: requests library
- `.env` presence and validity (MIMO_BASE_URL, MIMO_API_KEY required)
- Video delivery mode (public-host if MIMO_PUBLIC_BASE+MIMO_UPLOAD_CMD set, else base64)

**If `.env` missing**: Copy `/path/to/pku-learner/.env.template` to workspace, have user fill in MiMo credentials. Explain delivery options (see references/mimo-api.md).

**Add to `.gitignore`**:
```
# PKU course recordings (large, copyrighted)
<semester>/<course-slug>/recordings/
```

### Phase 1: Browser Capture (Interactive)

**Goal**: Extract course recordings index + m3u8 URLs + authentication cookies.

Use agent-browser in headed mode so the user can manually complete IAAA login (SSO/2FA/WeChat). Follow [references/browser-capture.md](references/browser-capture.md) for the detailed workflow:

1. `agent-browser --headed --session-name pku-course open https://course.pku.edu.cn`
2. User logs in (IAAA)
3. Navigate to the specific course → 课堂实录/课程回放 section
4. Extract lesson list (titles, dates, watch links) via `snapshot` + `eval` → save `manifest.json`
5. Click first lesson, wait for player to load
6. Capture network traffic: `agent-browser network requests --filter '(m3u8|mp4|key)'` → identify HLS playlist URLs
7. Navigate through all lessons, capture each m3u8 URL → save to `manifest.tsv` (columns: lesson_id, date, m3u8_url)
8. Export cookies: `agent-browser state save cookies-state.json` then extract to Netscape format for yt-dlp (see browser-capture.md for conversion script)
9. `agent-browser close` to free daemon

**Output files**:
- `manifest.tsv`: lesson index with m3u8 URLs
- `cookies.txt`: Netscape-format cookies for yt-dlp AES-128 key decryption

**Common issues**:
- Token redaction: Use `btoa(unescape(encodeURIComponent(JSON.stringify(...))))` in eval to bypass
- Headed flag ignored: Run `agent-browser close --all` first if daemon already running
- Different video platforms: Some courses use polyv/超星/ClassIn instead of HLS. Adapt capture accordingly.

### Phase 2: Download (Script)

Run `download.sh` to fetch all recordings via yt-dlp:

```bash
./scripts/download.sh manifest.tsv cookies.txt ./videos
```

This uses `yt-dlp --cookies cookies.txt --hls-prefer-native` to download HLS streams with AES-128 decryption. Outputs MP4 files named `lesson-01-<date>.mp4`, `lesson-02-<date>.mp4`, etc.

**Parallel with Phase 4** (treehole): While downloads run, start gathering treehole intelligence (see Phase 4).

### Phase 3: Segment (Script)

Run `segment.sh` to chunk videos with overlap:

```bash
./scripts/segment.sh ./videos ./segments
```

Chunk size auto-selected based on delivery mode (from `.env`):
- **Public-host mode** (MIMO_PUBLIC_BASE set): 800s chunks + 60s overlap → ~13min, well under 300MB
- **Base64 mode** (no public host): 120s chunks + 15s overlap → ~2min, well under 50MB

Uses ffmpeg `-c copy` (stream copy, no re-encoding) for speed. Outputs `segments/<lesson-dir>/<lesson>_part000.mp4`, `part001.mp4`, etc.

### Phase 4: Treehole Intel (Interactive, parallel to 2-3)

**Goal**: Gather exam logistics + course intel from PKU Treehole (treehole.pku.edu.cn).

Use agent-browser (headed, user logs in manually). Follow [references/treehole.md](references/treehole.md):

1. `agent-browser --headed open https://treehole.pku.edu.cn/`
2. User logs in
3. Search by professor name (e.g., "陈钟") and course name (e.g., "网络和信息安全")
4. Extract relevant posts (考核方式, 签到, 工作量, 实验室信息, student feedback)
5. Save to `treehole/posts.md` with post IDs, dates, and key intel quoted

**Intel to capture**: 考核构成 (exam/project weights), 是否签到, 工作量评价, 实验室位置, 课程特点.

### Phase 5: Analyze (Script)

Run `analyze.py` to transcribe all segments via MiMo v2.5:

```bash
cd recordings
python3 ../scripts/analyze.py
```

**What it does**:
- Reads `.env` for MiMo config
- Auto-detects delivery mode:
  - **Public-host**: Uploads segments via `MIMO_UPLOAD_CMD`, sends `video_url` to MiMo
  - **Base64**: Encodes small segments inline (≤50MB), sends in message content
- Calls MiMo v2.5 API with extraction prompt (see prompts/extract.md)
- Handles `finish_reason="length"` via continuation loop (up to 4 rounds)
- Concurrent processing (MIMO_CONCURRENCY workers, default 8)
- Outputs:
  - `raw_transcripts/<lesson>/<lesson>_part000.md` (per-chunk transcripts)
  - `raw_transcripts/<lesson>/<lesson>_part000.meta.json` (timing, tokens, finish_reason)
  - `usage.jsonl` (cost tracking)

**Monitoring**: Tail `analyze.log` for progress. Expected: ~90-160s per chunk, 0 failures. Short output files (<1KB) are valid (empty classroom / lecture-end silence).

**Cost estimate**: ~210 chunks × 60k input + 10k output → ~$3-5 total for a 14-lecture course.

See [references/mimo-api.md](references/mimo-api.md) for API limits and troubleshooting.

### Phase 6: Merge (Script)

Run `merge.py` to concatenate per-chunk transcripts into per-lesson files:

```bash
python3 ../scripts/merge.py
```

Outputs `merged_transcripts/lesson-01-<date>.md`, etc. (~2-3MB total for 14 lectures). Drops empty-classroom chunks. Marks overlap boundaries for later deduplication.

### Phase 7: Synthesize Review Materials (Your work)

This is where you synthesize the final deliverables. Read the merged transcripts + treehole intel, then write:

#### 7a. Lecture Notes (`exam-review/lectures/`)

For each lesson, create `LNN-<topic>.md` (e.g., `L03-分组密码DES-AES.md`):
- Read `merged_transcripts/lesson-NN-<date>.md`
- **Fix ASR errors**: "陈了明"→"陈子明", homophone typos
- **De-duplicate overlap**: 60s overlaps between chunks produce repeated content
- **Unify terminology**: Consistent Chinese/English terms across lectures
- **Preserve fidelity**: Keep all substantive content, lecturer emphasis ("会考"/"重要"), formulas, algorithms
- Use the lecture-note.md prompt as guidance

#### 7b. Review Pack (`exam-review/review/`)

Create 7 files using the prompts in `prompts/review-pack.md`:

1. **00-考试范围与课程总览.md**: Course structure, exam format (from treehole), module breakdown, study strategy
2. **01-知识图谱.md**: Full knowledge hierarchy by topic (密码学/PKI/网络安全/区块链/AI安全), with priority stars (★★★/★★/★)
3. **02-必背概念清单.md**: Terminology definitions (中英对照), alphabetized
4. **03-必背公式算法协议.md**: All formulas, algorithms, protocol flows (RSA/DH/AES/DES/PBFT/etc), with calculation examples
5. **04-高频考点与重点标记.md**: Extract all lecturer emphasis ("会考"/"重要"/"注意"/"记住") with source timestamps. 38+ exam-critical points.
6. **05-易混淆概念辨析.md**: Side-by-side comparisons of confusable pairs (MAC vs 签名, CBC vs CTR, PoW vs BFT, etc). ~25 pairs.
7. **06-冲刺checklist.md**: 24-hour pre-exam checklist (formula drills, concept speed-runs, calculation practice)

**README.md**: Usage guide, data sources, quick-start paths for different study timelines.

**sources/treehole.md**: Copy from `treehole/posts.md`, organized by relevance.

**Key principles**:
- Extract, don't invent. Every fact should trace to a transcript or treehole post.
- Prioritize exam utility. Heavy on formulas/algorithms/protocols, light on pure history.
- Use tables for comparisons. Clear, scannable formatting.

#### Quality checks
Before finalizing:
- [ ] All lectures covered in `lectures/`
- [ ] All 7 review docs complete
- [ ] README navigable
- [ ] No placeholder TODOs or "待补充"
- [ ] Formulas renderable (LaTeX-style ok)
- [ ] File sizes reasonable (~100KB total for review pack)

## Script Reference

| Script | Purpose | Inputs | Outputs |
|--------|---------|--------|---------|
| `check_env.sh` | Verify tools + .env | workspace dir | status report, setup guidance |
| `download.sh` | Fetch videos | manifest.tsv, cookies.txt | MP4 files |
| `segment.sh` | Chunk with overlap | video dir, output dir | segment MP4s |
| `upload.sh` | Host-agnostic upload | segment path | (remote, via MIMO_UPLOAD_CMD) |
| `analyze.py` | MiMo transcription | segments/, .env | raw_transcripts/, usage.jsonl |
| `merge.py` | Concat per-lesson | raw_transcripts/ | merged_transcripts/ |

All scripts read config from `.env` in the workspace root. No hardcoded paths.

## Configuration (`.env`)

Copy `.env.template` to workspace and fill:

```
MIMO_BASE_URL=http://localhost:23000        # required
MIMO_API_KEY=sk-...                         # required (Bearer token)
MIMO_MODEL=mimo-v2.5                        # optional, default shown

# Video delivery mode (both must be set for public-host, else base64):
MIMO_PUBLIC_BASE=https://example.com/videos # public read URL prefix
MIMO_UPLOAD_CMD=rsync -az {src} user@host:/var/www/{dst}  # upload command with placeholders

MIMO_CONCURRENCY=8                          # parallel workers
```

**Delivery modes**:
- **Public-host** (MIMO_PUBLIC_BASE + MIMO_UPLOAD_CMD set): Larger chunks (800s), fewer API calls, requires hosting infrastructure. `upload.sh` runs your command with `{src}` = local file, `{dst}` = relative path.
- **Base64** (neither set): Smaller chunks (120s), more API calls (~7x), zero infrastructure. Inline encoding.

See [references/mimo-api.md](references/mimo-api.md) for setup examples.

## Troubleshooting

**Download fails (401 AES key)**:
- Cookies expired. Re-run Phase 1 to refresh `cookies.txt`.

**MiMo API error "Invalid token"**:
- Ensure `.env` has `Authorization: Bearer` format (not `api-key`).
- Check `MIMO_BASE_URL` is reachable: `curl -H "Authorization: Bearer $MIMO_API_KEY" $MIMO_BASE_URL/v1/models`

**Empty transcripts for non-empty videos**:
- Re-run that chunk: `rm raw_transcripts/<lesson>/<chunk>.md` and re-run `analyze.py`. Transient MiMo issue.

**Agent-browser headed mode not working**:
- Daemon already running headless: `agent-browser close --all`, then restart.

**Segment files >300MB (public-host) or >50MB (base64)**:
- Edit `segment.sh` to reduce chunk size. Re-segment.

**Upload fails**:
- Test `MIMO_UPLOAD_CMD` manually: `export src=/tmp/test.mp4 dst=test/test.mp4; eval "${MIMO_UPLOAD_CMD}"`.
- Verify rsync/scp target is reachable and writable.

## Testing the Skill

After creation, verify it appears:
```bash
# Should list pku-learner
ls ~/.factory/skills/pku-learner/

# Test on a new course
# (pick a small course with 1-2 lectures for quick validation)
```

## References

Detailed sub-workflows:
- [references/browser-capture.md](references/browser-capture.md): agent-browser capture sequence, cookie export, token redaction bypass
- [references/mimo-api.md](references/mimo-api.md): API limits, delivery modes, pricing, auth troubleshooting
- [references/treehole.md](references/treehole.md): intel gathering strategy, search patterns

Prompts:
- [prompts/extract.md](prompts/extract.md): Raw fidelity-first extraction prompt for MiMo
- [prompts/lecture-note.md](prompts/lecture-note.md): Lecture note synthesis guidance
- [prompts/review-pack.md](prompts/review-pack.md): Review materials structure and priorities
