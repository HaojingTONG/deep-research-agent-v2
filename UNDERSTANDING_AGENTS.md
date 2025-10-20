# 理解Agent工作流程 - 完整解析

## 🎯 核心问题：为什么报告是空的？

你运行了项目，但看到：
```
Sources Analyzed: 0                    ← 问题！
Average Evidence Quality: 0.00/5.0     ← 问题！
Key Findings: (空)                      ← 问题！
```

**根本原因**：代码中有 `# TODO: Parse from response`，意味着：
1. ✅ LLM被调用了
2. ✅ LLM返回了响应
3. ❌ **但是响应没有被解析！**
4. ❌ 所以所有变量都是空的

## 📊 完整的Agent流程图

### 文字版本

```
START
  │
  ▼
┌─────────────────────────────────────────┐
│ 1. CLARIFY Agent                        │
│    输入: topic = "量子计算的未来"      │
│    │                                     │
│    ├─→ 调用 Claude LLM                 │
│    ├─→ 提示: "分析主题，生成问题"     │
│    ├─→ 原来: clarified_topic = topic   │  ← TODO!
│    ├─→ 原来: questions = []            │  ← TODO!
│    │                                     │
│    ├─→ **修复后**: 解析LLM响应        │  ← NEW!
│    │                                     │
│    输出:                                 │
│    ├─ clarified_topic: "量子计算的最新突破..." │
│    └─ research_questions: [             │
│         "当前的技术限制是什么？",       │
│         "最近有哪些突破？",             │
│         "对医疗行业的影响？"            │
│       ]                                  │
└─────────────────────────────────────────┘
  │
  ▼
┌─────────────────────────────────────────┐
│ 2. PLAN Agent                           │
│    输入: clarified_topic, questions[]   │
│    │                                     │
│    ├─→ 调用 Claude LLM                 │
│    ├─→ 原来: search_queries = []       │  ← TODO!
│    │                                     │
│    ├─→ **修复后**: 解析搜索查询        │  ← NEW!
│    │                                     │
│    输出:                                 │
│    └─ search_queries: [                 │
│         "quantum computing breakthrough 2024", │
│         "quantum computer limitations",  │
│         "quantum medicine applications", │
│         "quantum finance impact",        │
│         "quantum cryptography"           │
│       ]                                  │
└─────────────────────────────────────────┘
  │
  ▼
┌─────────────────────────────────────────┐
│ 3. ACQUIRE Agent                        │
│    输入: search_queries[] (5个查询)     │
│    │                                     │
│    ├─→ 对每个查询:                     │
│    │   ├─ DuckDuckGo搜索 (5个结果)    │
│    │   └─ 并行抓取URL (Trafilatura)    │
│    │                                     │
│    输出:                                 │
│    └─ evidence: [                       │
│         { url, title, content, query }, │
│         { url, title, content, query }, │
│         ...  (5 queries × 5 = 25 items) │
│       ]                                  │
└─────────────────────────────────────────┘
  │
  ▼
┌─────────────────────────────────────────┐
│ 4. SCORE Agent                          │
│    输入: evidence[] (25个，无评分)      │
│    │                                     │
│    ├─→ 对每个evidence:                 │
│    │   ├─ 调用LLM评分 (0-5)            │
│    │   └─ 评估: 相关性+可信度+质量     │
│    │                                     │
│    ├─→ 过滤: score < 2 的被移除        │
│    │                                     │
│    输出:                                 │
│    └─ evidence: [                       │
│         { ..., score: 4.5 },            │
│         { ..., score: 3.5 },            │
│         { ..., score: 3.0 },            │
│         ...  (约15个高质量items)         │
│       ]                                  │
└─────────────────────────────────────────┘
  │
  ▼
┌─────────────────────────────────────────┐
│ 5. ALIGN Agent                          │
│    输入: evidence[] (15个，有评分)      │
│    │                                     │
│    ├─→ 按URL去重                       │
│    ├─→ (未来) 识别相似内容             │
│    ├─→ (未来) 合并冲突信息             │
│    │                                     │
│    输出:                                 │
│    ├─ evidence: [] (去重后)            │
│    └─ is_aligned: true                  │
└─────────────────────────────────────────┘
  │
  ▼
┌─────────────────────────────────────────┐
│ 6. SYNTHESIZE Agent                     │
│    输入: evidence[], topic, questions   │
│    │                                     │
│    ├─→ 准备模板数据                    │
│    ├─→ 使用 Jinja2                     │
│    ├─→ 渲染 report.md.j2               │
│    │                                     │
│    输出:                                 │
│    └─ report: """                       │
│         # 研究报告: 量子计算的未来      │
│                                          │
│         ## 关键发现                     │
│         1. 突破: ...                    │
│         2. 限制: ...                    │
│         3. 应用: ...                    │
│         """                              │
└─────────────────────────────────────────┘
  │
  ▼
┌─────────────────────────────────────────┐
│ 7. EVALUATE Agent                       │
│    输入: evidence[], report, questions  │
│    │                                     │
│    ├─→ 检查: evidence数量 >= 3?        │
│    ├─→ 检查: 平均分 >= 3.0?            │
│    ├─→ 检查: 报告长度 >= 500?          │
│    │                                     │
│    ├─→ 计算 completeness_score         │
│    ├─→ 识别 research_gaps              │
│    │                                     │
│    输出:                                 │
│    ├─ is_complete: true/false          │
│    ├─ completeness_score: 0.0-1.0      │
│    └─ research_gaps: []                │
└─────────────────────────────────────────┘
  │
  ▼
完成 OR 继续?
  │
  ├─→ is_complete = true → END ✅
  │
  └─→ is_complete = false & iteration < 3
      │
      └─→ 回到 PLAN (生成新查询)
```

## 🔧 修复的详细内容

### 修复 1: Clarify Agent

**位置**: `src/agents/clarify.py:24-101`

**问题**:
```python
# Line 40-41 (修复前)
clarified_topic = topic  # TODO: Parse from response
questions = []  # TODO: Parse from response
```

**修复**:
```python
# 1. 改进提示格式
prompt = f"""...
Provide your response in this EXACT format:

CLARIFIED TOPIC:
[One clear, focused sentence]

RESEARCH QUESTIONS:
1. [First question]
2. [Second question]
...
"""

# 2. 解析响应
content = response.content
clarified_topic = extract_topic(content)      # 提取主题
questions = extract_questions(content)        # 提取问题列表

# 3. Fallback逻辑
if not questions:
    questions = [default_questions...]
```

### 修复 2: Plan Agent

**位置**: `src/agents/plan.py:26-102`

**问题**:
```python
# Line 42-43 (修复前)
search_queries = []  # TODO: Parse from response
strategy = ""  # TODO: Parse from response
```

**修复**:
```python
# 1. 结构化提示
prompt = f"""...
SEARCH QUERIES:
1. [Query 1]
2. [Query 2]
...

STRATEGY:
[Brief description]
"""

# 2. 解析
search_queries = extract_queries(content)
strategy = extract_strategy(content)

# 3. Fallback
if not search_queries:
    search_queries = [question[:100] for question in questions]
```

### 修复 3: Align Agent

**位置**: `src/agents/align.py:26-43`

**问题**:
```python
# Line 27 (修复前)
evidence_groups = []  # TODO: Implement clustering/grouping logic

# 导致后续的 for loop 永远不执行
for group in evidence_groups:  # 空列表！
    ...
```

**修复**:
```python
# 1. 简单的URL去重
seen_urls = set()
aligned_evidence = []
for item in evidence:
    url = item.get("url", "")
    if url and url not in seen_urls:
        seen_urls.add(url)
        aligned_evidence.append(item)

# 2. 直接返回（跳过复杂聚类）
return {"evidence": aligned_evidence, "is_aligned": True}
```

### 修复 4: Evaluate Agent

**位置**: `src/agents/evaluate.py:54-93`

**问题**:
```python
# Line 52-54 (修复前)
is_complete = True  # TODO: Parse from response
completeness_score = 0.0  # TODO: Parse from response
gaps = []  # TODO: Parse from response
```

**修复**:
```python
# 使用启发式规则评估
is_complete = (
    len(evidence) >= 3 and
    avg_score >= 3.0 and
    len(report) > 500
)

# 计算完整度分数
completeness_score = min(1.0, (len(evidence) / 10) * (avg_score / 5.0))

# 识别gaps
gaps = []
if len(evidence) < 5:
    gaps.append("Need more diverse sources")
if avg_score < 3.5:
    gaps.append("Need higher quality sources")
```

## 🧪 如何验证修复

### 步骤 1: 可视化workflow

```bash
source venv/bin/activate
python visualize_workflow.py
```

看到完整的agent流程图。

### 步骤 2: 测试单个agent

```bash
python test_agents_fixed.py
```

应该看到：
```
[1/3] CLARIFY AGENT
  Clarified Topic: ✅ 有内容
  Research Questions (3): ✅ 有3个问题

[2/3] PLAN AGENT
  Search Queries (5): ✅ 有5个查询

[3/3] ACQUIRE AGENT
  Evidence Items: 10 ✅ 有10个证据

🎉 SUCCESS! Agents are now producing content.
```

### 步骤 3: 完整运行

```bash
python src/cli.py run "AI in healthcare 2024" -o test_report.md
```

检查输出：
```bash
cat test_report.md | head -20
```

应该看到实际内容，而不是空报告。

### 步骤 4: 查看日志

```bash
# 查看audit日志
tail -50 src/data/runs/audit.ndjson | grep -E "(clarify|plan|acquire)"

# 查看生成的证据文件
ls -lh src/data/runs/*_evidence.jsonl

# 查看report文件
ls -lh src/data/runs/*_report.md
```

## 📊 Agent产出示例

### Clarify Agent 产出

```json
{
  "clarified_topic": "Artificial Intelligence applications in healthcare diagnosis and treatment in 2024",
  "research_questions": [
    "What are the latest AI diagnostic tools being used in healthcare?",
    "How is AI improving treatment personalization?",
    "What are the regulatory challenges for AI in healthcare?",
    "What is the accuracy of AI vs human doctors in diagnosis?"
  ]
}
```

### Plan Agent 产出

```json
{
  "search_queries": [
    "AI healthcare diagnosis 2024",
    "artificial intelligence medical treatment",
    "AI vs doctor accuracy diagnosis",
    "FDA approved AI medical devices",
    "machine learning healthcare applications",
    "AI personalized medicine 2024"
  ],
  "research_strategy": "Focus on recent clinical studies, FDA approvals, and real-world deployment cases."
}
```

### Acquire Agent 产出

```json
{
  "evidence": [
    {
      "query": "AI healthcare diagnosis 2024",
      "url": "https://example.com/ai-diagnosis",
      "title": "AI Achieves 95% Accuracy in Cancer Detection",
      "content": "Recent study shows...[2500 characters]",
      "score": null
    },
    // ... 20+ more items
  ]
}
```

### Score Agent 产出

```json
{
  "evidence": [
    {
      "query": "AI healthcare diagnosis 2024",
      "url": "https://example.com/ai-diagnosis",
      "title": "AI Achieves 95% Accuracy in Cancer Detection",
      "content": "Recent study shows...",
      "score": 4.5  // ← Added by score agent
    },
    {
      "score": 3.5
    },
    // Items with score < 2 removed
  ]
}
```

### Synthesize Agent 产出

```markdown
# Research Report: AI in Healthcare 2024

**Generated:** 2025-10-20T19:34:28+00:00
**Sources Analyzed:** 15
**Average Evidence Quality:** 3.8/5.0

## Executive Summary

This report presents findings on AI applications in healthcare...

## Key Findings

### Finding 1: AI Diagnostic Accuracy

**Quality Score:** 4.5/5.0
**Source:** https://example.com/ai-diagnosis

AI systems have achieved 95% accuracy in cancer detection...

### Finding 2: FDA Approvals

**Quality Score:** 4.0/5.0
**Source:** https://example.com/fda-ai

The FDA has approved 10 new AI medical devices in 2024...

[更多内容...]
```

## 🎯 关键要点

1. **Agent不自动工作** - 需要正确解析LLM响应
2. **每个Agent都有特定输入/输出** - 形成pipeline
3. **State是字典** - 使用 `state.get()` 而不是 `state.attribute`
4. **Fallback很重要** - 如果解析失败要有默认行为
5. **日志是你的朋友** - 检查 `audit.ndjson` 了解发生了什么

## 📚 相关文档

- `AGENT_WORKFLOW_GUIDE.md` - 详细的agent指南
- `FIXES.md` - 所有修复的技术细节
- `visualize_workflow.py` - 可视化工具
- `debug_agents.py` - 调试工具
- `test_agents_fixed.py` - 测试脚本

## 🚀 下一步

```bash
# 1. 运行完整查询
python src/cli.py run "Your research topic" -o report.md

# 2. 查看生成的报告
cat report.md

# 3. 如果还是空的，运行debug
python debug_agents.py

# 4. 查看日志找到问题
tail -100 src/data/runs/audit.ndjson
```

现在你完全理解了agent的工作流程！🎉
