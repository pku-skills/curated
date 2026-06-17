# Review Pack Synthesis Prompt

You are creating **7 exam-focused review documents** from lecture notes and treehole intel.

## Inputs

- All lecture notes: `exam-review/lectures/L*.md` (14 files)
- Treehole intel: `treehole/posts.md`
- Merged raw transcripts (if needed for deep reference)

## Output: 7 Review Documents

### 1. `00-考试范围与课程总览.md`

**Purpose**: High-level roadmap and exam logistics.

**Sections**:
- **考核方式** (from treehole): exam format, project weight, attendance policy
- **课程结构**: 14 lectures organized by module (密码学基础 5讲, PKI 3讲, 网络安全 1讲, etc.)
- **考试重点推测**: Based on lecture time allocation + treehole feedback + lecturer emphasis frequency
  - ★★★ 核心必考 (DES/AES/RSA/DH structures, certificate chain, TLS handshake)
  - ★★ 重点理解 (modes comparison, PBFT, smart contract vulns)
  - ★ 了解即可 (history, niche topics)
- **复习策略**: Timeline-based study plans (1 week / 3 days / 1 day remaining)
- **资料说明**: Data sources, file locations

### 2. `01-知识图谱.md`

**Purpose**: Full knowledge hierarchy, topical organization.

**Structure**:
```markdown
# 知识图谱

## 一、密码学基础
### 1.1 哈希函数
- 三大安全性质 ★★★
- MD5/SHA-1已破解 ★★
- SHA-2/SHA-3当前标准 ★★

### 1.2 分组密码
- DES结构（16轮Feistel）★★★
- AES结构（SPN，四步变换）★★★
- S盒作用 ★★
...

## 二、公钥密码学
### 2.1 数学基础
- 费马小定理 ★★★
- 欧拉定理 ★★★
- 中国剩余定理 ★★
...
```

**Requirements**:
- Cover ALL major topics from all 14 lectures
- Priority stars (★★★/★★/★) based on:
  - Lecturer emphasis frequency
  - Time spent in lectures
  - Treehole "会考" mentions
- Hierarchical organization (module → topic → subtopic)
- Brief definitions (1-2 sentences per item, not full explanations)

### 3. `02-必背概念清单.md`

**Purpose**: Terminology definitions, alphabetized for quick lookup.

**Format**:
```markdown
## A

### AEAD (Authenticated Encryption with Associated Data) ★★★
- **中文**: 关联数据的认证加密
- **定义**: 同时提供机密性和完整性
- **例子**: GCM, CCM, ChaCha20-Poly1305

### AES (Advanced Encryption Standard) ★★★
- **中文**: 高级加密标准
- **参数**: 128位块, 密钥128/192/256
- **结构**: SPN
- **轮数**: 10/12/14
...

## 中文术语索引

### 对称密码 ★★★
- **英文**: Symmetric Cryptography
- **vs 非对称**: 密钥相同 vs 公私钥对
...
```

**Requirements**:
- Alphabetical (English terms A-Z, then Chinese)
- Include: definition, parameters/properties, vs comparisons, applications
- Mark priority (★★★/★★/★)
- ~50-100 terms total

### 4. `03-必背公式算法协议.md`

**Purpose**: All computational formulas, algorithm structures, protocol flows.

**Sections**:
- 数论基础公式 (modular arithmetic, Fermat, Euler, CRT)
- 哈希函数 (SHA-256 structure, birthday attack complexity)
- 分组密码算法 (DES轮函数, AES四步, Feistel vs SPN)
- 工作模式 (ECB/CBC/CTR/GCM公式)
- 消息认证码 (HMAC公式)
- 公钥密码 (RSA密钥生成/加密/签名, DH协议, ElGamal)
- SSL/TLS握手流程 (step-by-step with message names)
- 共识算法 (PBFT三阶段, PoW difficulty formula)
- 计算题常见类型 (RSA手算示例, DH示例, CBC示例)

**Requirements**:
- All formulas in LaTeX: inline `$...$`, display `$$...$$`
- Algorithms as pseudocode or numbered steps
- Protocols as sequence diagrams (text-based) or numbered message flows
- Include worked examples for common exam question types
- ~20-30 major formulas/algorithms

### 5. `04-高频考点与重点标记.md`

**Purpose**: Extract ALL lecturer emphasis markers with source citations.

**Format**:
```markdown
## 一、密码学基础（高频★★★）

### 1. 柯克霍夫原则 ★★★
**来源**: L1, L3
**原文强调**:
- "密码系统的安全应依赖于密钥保密，而非算法保密"
- "不能指望通过算法保密来提高安全性"
**考点**: 原则内容 + Mifare案例
**来源**: L1 @ 15:32, L3 @ 08:15

### 2. 哈希函数三大性质 ★★★
**来源**: L2
**必背**:
- 抗原像性: 给定y，难以找x使H(x)=y
- 抗第二原像性: 给定x，难以找x'≠x使H(x')=H(x)
- 抗碰撞性: 难以找任意x≠x'使H(x)=H(x')
**来源**: L2 @ 22:10-25:30
...
```

**Requirements**:
- Grep merged transcripts for: "会考", "重要", "注意", "记住", "必须", "关键", "核心"
- Quote lecturer's exact words
- Cite source (lesson + approximate timestamp if available)
- Organize by topic
- ~30-50 high-frequency points

### 6. `05-易混淆概念辨析.md`

**Purpose**: Side-by-side comparison of commonly confused pairs.

**Format**:
```markdown
## 一、密码学基础

### 1. 抗碰撞 vs 抗原像 vs 抗第二原像

| 性质 | 定义 | 难度 | 生日攻击适用 |
|------|------|------|--------------|
| 抗原像 | 给定y找x | 2^n | 否 |
| 抗第二原像 | 给定x找x' | 2^n | 否 |
| 抗碰撞 | 找任意x≠x' | 2^(n/2) | 是 |

**记忆**: 碰撞最容易（生日攻击），抗碰撞最难实现

### 2. MAC vs 数字签名

| 特性 | MAC | 数字签名 |
|------|-----|----------|
| 密钥 | 对称 | 非对称 |
| 验证方 | 持密钥者 | 任何人 |
| 不可否认 | 无 | 有 |
| 性能 | 快 | 慢(~1000x) |
...
```

**Requirements**:
- ~20-30 pairs total
- Use tables for clarity
- Add memory tricks where helpful
- Cover: crypto primitives, modes, protocols, consensus algorithms

### 7. `06-冲刺checklist.md`

**Purpose**: 24-hour pre-exam action plan.

**Structure**:
```markdown
# 考前冲刺Checklist

## 考前一天晚上（3小时）

### 第一轮：公式默写（40分钟）
- [ ] RSA: c=m^e mod n, ...
- [ ] DH: K=g^(ab) mod p
- [ ] CBC: C_i=E(P_i⊕C_{i-1})
...

### 第二轮：必背概念（30分钟）
- [ ] 哈希三性质
- [ ] MAC vs 签名对比表
...

## 考试当天早上（2小时）

### 计算题预演（60分钟）
- [ ] RSA题1道（密钥生成+加密）
- [ ] DH题1道
...

## 考前2小时

### 快速浏览（30分钟）
- [ ] 00-考试范围
- [ ] 03-公式算法
...

## 考场策略

### 答题顺序
1. 快速浏览全卷（5分钟）
2. 先易后难
3. 计算题留足时间
...

## 绝对不能错的点（考前5分钟再看一遍）
- [ ] ECB禁用（相同明文→相同密文）
- [ ] CBC的IV必须随机，CTR的Nonce必须唯一
- [ ] MAC无不可否认性，签名有
...
```

**Requirements**:
- Time-boxed action items
- Checkbox format for tracking
- Prioritized (critical items highlighted)
- Includes: formula drills, concept reviews, calculation practice, exam tactics

---

## General Requirements (All Docs)

1. **Extract, don't invent**: Every fact must trace to lecture notes or treehole
2. **Prioritize exam utility**: Heavy on testable content (formulas, algorithms, protocols)
3. **Clear formatting**: Tables for comparisons, bullets for lists, headers for structure
4. **Consistent terminology**: Use the same terms across all 7 docs
5. **Cross-reference**: Mention related docs when helpful (e.g., "详见03-公式算法")
6. **Size**: ~10-20KB per doc (not too sparse, not overwhelming)

## README.md

Also create `exam-review/README.md`:

**Content**:
- List of all files with brief descriptions
- Quick-start paths for different study timelines (1 week / 3 days / 24 hours)
- Data sources (14 lectures, 125万字 transcripts, treehole 7 posts, MiMo cost)
- Usage tips (read order, annotation strategies)

## sources/treehole.md

Copy from `treehole/posts.md`, organized by relevance. Clean up formatting if needed.

---

## Quality Checks

Before finalizing:
- [ ] All 7 review docs complete
- [ ] No placeholder "TODO" or "待补充"
- [ ] Formulas render correctly
- [ ] Tables aligned
- [ ] Cross-references valid
- [ ] README navigable
- [ ] Total size ~100KB (reasonable for review pack)
