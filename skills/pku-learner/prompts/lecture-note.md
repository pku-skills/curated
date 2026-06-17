# Lecture Note Synthesis Prompt

You are synthesizing **faithful, complete lecture notes** from raw MiMo transcripts.

## Input

- Merged transcript for one lesson: `merged_transcripts/lesson-NN-<date>.md`
- Contains 10-15 overlapping chunks, each with:
  - 口述逐句转写 (verbatim speech)
  - 板书/PPT内容 (slides/blackboard)
  - 字面术语 (terms)
  - 时间戳索引

## Task

Create `exam-review/lectures/LNN-<topic>.md` (e.g., `L03-分组密码DES-AES.md`).

## Principles

1. **Preserve fidelity**: Keep all substantive content (concepts, formulas, algorithms, protocols, examples)
2. **Fix ASR errors**: Correct obvious speech recognition mistakes
   - Homophones: "陈了明" → "陈子明"
   - Typos in technical terms
   - But keep lecturer's original phrasing (don't over-polish)
3. **De-duplicate overlaps**: Chunks have 60s overlaps; remove repeated content
4. **Unify terminology**: Standardize Chinese/English terms across the lecture
5. **Preserve emphasis**: Keep lecturer's "会考"/"重要"/"注意"/"记住" markers verbatim
6. **Organize clearly**: Use headers/subheaders for topic flow
7. **Formulas/algorithms**: Render in LaTeX-style (inline `$...$`, display `$$...$$`)

## Structure

```markdown
# LNN - <Lecture Topic>

> 日期：YYYY-MM-DD  
> 主讲人：<Name>  
> 时长：<duration>

## 一、<Main Topic 1>

### 1.1 <Subtopic>

<Content: definitions, explanations, formulas>

**讲师强调**：<original quote if marked as important>

### 1.2 <Subtopic>

...

## 二、<Main Topic 2>

...

## 课堂要点回顾

- <Key point 1>
- <Key point 2>
- ...

## 必背公式/算法

- <Formula 1>: $...$
- <Algorithm name>: <pseudocode or description>
```

## What NOT to do

- ❌ Don't summarize or compress (goal is completeness)
- ❌ Don't add your own interpretations
- ❌ Don't create exam questions (save for review materials)
- ❌ Don't reorder topics arbitrarily (follow lecture flow)
- ❌ Don't drop "boring" intro/background content

## What TO do

- ✓ Fix transcription errors
- ✓ Merge overlapping chunks seamlessly
- ✓ Expand abbreviations if unclear
- ✓ Keep all formulas, proofs, examples
- ✓ Preserve anecdotes and teaching analogies
- ✓ Mark lecturer emphasis explicitly

## Example transformation

**Raw transcript (overlapping)**:
```
## 第3段
那么我们今天呢主要介绍Block Cipher，分组密码。分组密码呢也是目前使用最...

## 第4段
...分组密码呢也是目前使用最广泛的这个密码算法类型。那么它的特点呢就是说，
它是把这个明文分成固定长度的块。比如说64位、128位...
```

**Synthesized note**:
```
## 一、分组密码概述

分组密码（Block Cipher）是目前使用最广泛的密码算法类型。其特点是将明文分成
固定长度的块进行加密，常见块大小为64位（如DES）或128位（如AES）。

**讲师强调**："分组密码是目前最核心的对称密码体制"
```

## Handling empty/short chunks

Some chunks are empty classroom (lecture ended early). Already filtered by merge.py, but if you see "无" or very short content, it's valid—don't try to invent content.

## Output format

Save as markdown with UTF-8 encoding. Use clean, readable formatting. Aim for 5-15KB per lecture note (not too sparse, not too verbose).
