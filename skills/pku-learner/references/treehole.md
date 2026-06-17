# Treehole Intelligence Gathering

How to extract course intel from PKU Treehole (treehole.pku.edu.cn).

## Goal

Gather non-technical course information to supplement lecture transcripts:
- 考核方式 (exam format, project weights)
- 签到政策 (attendance)
- 工作量评价 (workload feedback from past students)
- 实验室信息 (lab location, professor contact)
- 课程特点 (what makes this course unique/challenging)

## Workflow

### 1. Launch browser (headed, user login)

```bash
agent-browser --headed open https://treehole.pku.edu.cn/
```

User completes login (PKU unified auth).

### 2. Search by professor name

```bash
agent-browser snapshot -i
# Find search box, enter professor name
agent-browser type @eN "陈钟"  # example
agent-browser press Enter
agent-browser wait --load networkidle
```

### 3. Scan search results

```bash
agent-browser snapshot -i
```

Look for posts mentioning:
- Course name keywords (e.g., "网络和信息安全", "信息安全")
- Exam/project keywords ("考核", "考试", "大作业", "签到")
- Date relevance (prioritize recent semesters)

### 4. Click relevant posts and extract

For each relevant post:

```bash
agent-browser click @eM  # post link
agent-browser wait 2000
agent-browser snapshot
```

Extract:
- Post ID (#NNNNNNN)
- Date posted
- Main question/topic
- All comments (especially from students who took the course)

Use `eval` to scrape structured data:

```javascript
{
  id: document.querySelector('.post-id')?.textContent,
  date: document.querySelector('.post-date')?.textContent,
  title: document.querySelector('.post-title')?.textContent,
  content: document.querySelector('.post-content')?.textContent,
  comments: Array.from(document.querySelectorAll('.comment')).map(c => ({
    author: c.querySelector('.author')?.textContent,
    date: c.querySelector('.date')?.textContent,
    text: c.querySelector('.text')?.textContent
  }))
}
```

### 5. Search by course name

Repeat steps 2-4 with course name as search term (e.g., "网络和信息安全").

### 6. Compile into `treehole/posts.md`

Format:

```markdown
# 树洞 - 网络和信息安全（陈钟）相关帖子汇总

来源：treehole.pku.edu.cn
搜集日期：YYYY-MM-DD

## #8049767 (2026-03-04) — 本学期同学
> 计算机学院研究生课 网络和信息安全 陈钟老师 的考核方式是怎样的呀？

评论：
- Alice (03-10): 还好，大作业+考试
- Bob (03-12): 借楼问问这课是否签到呀
- Alice→Bob (03-19): 不签

**关键信息**：
- 考核方式：**大作业 + 期末考试**
- **不签到**
- 任务量评价：还好

## #7877131 (2025-12-12) — 关于陈钟实验室
> 求问计算机学院陈钟老师是哪个实验室的呀

评论：
- Alice: **元宇宙所信息安全实验室**

...
```

### 7. Close browser

```bash
agent-browser close
```

## What to Capture

Prioritize actionable intel:

| Category | Examples | Why it matters |
|----------|----------|----------------|
| **考核构成** | "大作业40% + 期末60%", "只有考试", "项目+报告+考试" | Study strategy |
| **签到政策** | "不签到", "每节课签", "随机抽查" | Attendance planning |
| **工作量** | "还好", "事儿不少", "轻松水课", "很卷" | Time allocation |
| **考试难度** | "开卷", "闭卷", "题目难", "偏重计算" | Preparation focus |
| **实验室位置** | "燕园大厦1020", "理科楼" | Office hours |
| **课程特点** | "密码学深入", "偏应用", "理论多" | Expectation setting |

## Search Tips

**Effective keywords**:
- Professor name (中文全名)
- Course name (官方 + 常用简称)
- Generic terms: "考核", "考试", "作业", "签到", "工作量"
- Semester-specific: "26春", "25秋"

**Filter by date**:
- Prioritize posts from the **current or previous semester** (most relevant policies)
- Older posts (>2 years) may be outdated but still useful for general course characteristics

**Cross-reference**:
- If multiple posts give conflicting info (e.g., one says "签到", another says "不签"), note the semester/date and mark as "可能变化"

## Output Format

Keep it concise and scannable:
- Group by post (with post ID for traceability)
- Extract direct quotes for factual claims
- Summarize key intel at the end of each post
- Add a "关键信息汇总" section at the end for quick reference

## Common Issues

**Login required**:
- Treehole requires PKU auth. User must log in manually via agent-browser headed mode.

**Search returns many irrelevant posts**:
- Refine keywords. Use full professor name + course name together.
- Scan first page only (most relevant posts surface quickly).

**Posts are images (screenshots)**:
- If a post is a screenshot, use `agent-browser snapshot` and describe what you see, or note it as "图片内容无法提取".

## Integration with Review Materials

Treehole intel feeds into:
- **00-考试范围与课程总览.md**: Exam format section
- **sources/treehole.md**: Full quoted posts for reference

Don't mix treehole intel into lecture notes (keep technical vs. logistical separate).
