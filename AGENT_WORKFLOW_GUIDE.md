# Agent Workflow 完整指南

## 🔍 问题诊断

### 你的报告为什么是空的？

查看你的报告：
- ✅ Sources Analyzed: **0**  ← 问题在这里！
- ✅ Average Evidence Quality: **0.00/5.0**
- ✅ No Key Findings

**根本原因**：Agent没有正确解析LLM的响应，所以：
1. ❌ `clarify_node` 没有生成研究问题
2. ❌ `plan_node` 没有生成搜索查询
3. ❌ `acquire_node` 没有搜索内容
4. ❌ 最终报告是空的

## 📊 Agent Workflow 可视化

运行可视化工具：
```bash
source venv/bin/activate
python visualize_workflow.py
```

### 完整的工作流程

```
用户输入主题
    ↓
┌──────────────────┐
│  1. CLARIFY      │  细化研究问题
│  Input: topic    │
│  Output:         │
│  - clarified_topic       ← 原来返回空！
│  - research_questions[]  ← 原来返回空！
└────────┬─────────┘
         ↓
┌──────────────────┐
│  2. PLAN         │  生成搜索查询
│  Input:          │
│  - clarified_topic
│  - research_questions[]
│  Output:         │
│  - search_queries[]       ← 原来返回空！
│  - research_strategy
└────────┬─────────┘
         ↓
┌──────────────────┐
│  3. ACQUIRE      │  执行搜索和爬取
│  Input:          │
│  - search_queries[]
│  Output:         │
│  - evidence[]             ← 因为没有queries所以返回空！
│    * url
│    * title
│    * content
│    * score: null
└────────┬─────────┘
         ↓
┌──────────────────┐
│  4. SCORE        │  评分 (0-5)
│  Input: evidence[]
│  Output:         │
│  - evidence[] with scores
│  - Filters score < 2
└────────┬─────────┘
         ↓
┌──────────────────┐
│  5. ALIGN        │  去重和冲突解决
│  Input: evidence[]
│  Output:         │
│  - evidence[] (deduplicated)
│  - is_aligned: true
└────────┬─────────┘
         ↓
┌──────────────────┐
│  6. SYNTHESIZE   │  生成报告
│  Input: evidence[]
│  Output:         │
│  - report (markdown)
└────────┬─────────┘
         ↓
┌──────────────────┐
│  7. EVALUATE     │  评估完整性
│  Input:          │
│  - report
│  - evidence[]
│  Output:         │
│  - is_complete: bool
│  - completeness_score: 0-1
│  - research_gaps[]
└────────┬─────────┘
         ↓
   完成 or 继续？
    (最多3次迭代)
```

## 🔧 已修复的问题

### 1. **Clarify Agent** (src/agents/clarify.py:24-101)

**修复前**:
```python
clarified_topic = topic  # TODO: Parse from response
questions = []  # TODO: Parse from response
```

**修复后**:
- ✅ 使用结构化提示格式
- ✅ 解析 LLM 响应提取主题和问题
- ✅ 提供fallback逻辑

**测试**:
```bash
python -c "
import asyncio
from src.agents import clarify_node
state = {'topic': 'quantum computing'}
result = asyncio.run(clarify_node(state))
print(result.get('research_questions'))
"
```

### 2. **Plan Agent** (src/agents/plan.py:26-102)

**修复前**:
```python
search_queries = []  # TODO: Parse from response
```

**修复后**:
- ✅ 使用结构化提示格式
- ✅ 解析搜索查询列表
- ✅ 生成5-7个具体查询

### 3. **Align Agent** (src/agents/align.py:26-43)

**修复前**:
```python
evidence_groups = []  # TODO: Implement clustering/grouping logic
```

**修复后**:
- ✅ 实现简单的URL去重
- ✅ 直接传递证据（跳过复杂聚类）

### 4. **Evaluate Agent** (src/agents/evaluate.py:54-93)

**修复前**:
```python
is_complete = True  # TODO: Parse from response
completeness_score = 0.0  # TODO: Parse from response
```

**修复后**:
- ✅ 基于启发式规则评估完整性
- ✅ 计算completeness_score
- ✅ 识别研究gaps

## 🧪 测试修复

### 快速测试单个Agent

```bash
source venv/bin/activate

# 测试完整pipeline
python test_agents_fixed.py
```

预期输出：
```
[1/3] CLARIFY AGENT
  Clarified Topic: Quantum computing breakthroughs and applications
  Research Questions (3-5):
    1. What are the recent technical breakthroughs?
    2. What industries are being impacted?
    ...

[2/3] PLAN AGENT
  Search Queries (5-7):
    1. quantum computing breakthrough 2024
    2. quantum computing applications medicine
    ...

[3/3] ACQUIRE AGENT
  Evidence Items: 5-25

🎉 SUCCESS! Agents are now producing content.
```

### 完整运行

```bash
python src/cli.py run "What are the recent breakthroughs in quantum computing?" -o test_report.md
```

现在应该看到：
- ✅ Sources Analyzed: **10-25**
- ✅ Average Evidence Quality: **3.0-4.5/5.0**
- ✅ Actual findings and content

## 📝 每个Agent的详细工作

### Agent 1: CLARIFY

**目的**：将模糊的主题细化为具体的可回答问题

**输入**：
```python
{
    "topic": "量子计算"
}
```

**工作过程**：
1. 调用Claude LLM
2. 请求结构化格式输出
3. 解析响应提取：
   - 细化后的主题
   - 3-5个研究问题

**输出**：
```python
{
    "clarified_topic": "量子计算的最新突破、限制和行业应用",
    "research_questions": [
        "What are the current limitations of quantum computers?",
        "What recent breakthroughs have been achieved?",
        "How will quantum computing impact medicine and finance?"
    ]
}
```

### Agent 2: PLAN

**目的**：生成针对性的搜索查询

**输入**：
```python
{
    "clarified_topic": "...",
    "research_questions": [...]
}
```

**工作过程**：
1. 分析研究问题
2. 生成5-7个不同角度的搜索查询
3. 制定研究策略

**输出**：
```python
{
    "search_queries": [
        "quantum computing breakthrough 2024",
        "quantum computer limitations challenges",
        "quantum computing medicine applications",
        "quantum computing finance cryptography",
        "quantum supremacy latest news"
    ],
    "research_strategy": "Focus on recent peer-reviewed articles..."
}
```

### Agent 3: ACQUIRE

**目的**：执行搜索并获取网页内容

**输入**：
```python
{
    "search_queries": [...]
}
```

**工作过程**：
1. 对每个查询执行DuckDuckGo搜索 (5个结果/查询)
2. 并行抓取所有URL
3. 使用Trafilatura提取主要内容
4. 收集所有证据

**输出**：
```python
{
    "evidence": [
        {
            "query": "quantum computing breakthrough 2024",
            "url": "https://example.com/article1",
            "title": "Major Quantum Breakthrough Achieved",
            "content": "Full article text...",
            "score": null  # Will be scored next
        },
        # ... 10-25 more items
    ]
}
```

### Agent 4: SCORE

**目的**：评估每个证据的质量和相关性

**输入**：
```python
{
    "evidence": [...],  # Unscored
    "clarified_topic": "..."
}
```

**工作过程**：
1. 对每个证据调用LLM评分
2. 评分标准：
   - 相关性 (0-2分)
   - 来源可信度 (0-2分)
   - 内容质量 (0-1分)
3. 过滤掉 score < 2 的低质量证据

**输出**：
```python
{
    "evidence": [
        {
            ...,
            "score": 4.5
        },
        {
            ...,
            "score": 3.0
        },
        # Low quality items (score < 2) filtered out
    ]
}
```

### Agent 5: ALIGN

**目的**：去重和解决冲突

**输入**：
```python
{
    "evidence": [...]  # Scored
}
```

**工作过程**：
1. 按URL去重
2. (未来) 识别相似内容
3. (未来) 解决矛盾信息

**输出**：
```python
{
    "evidence": [...],  # Deduplicated
    "is_aligned": true
}
```

### Agent 6: SYNTHESIZE

**目的**：生成综合报告

**输入**：
```python
{
    "clarified_topic": "...",
    "research_questions": [...],
    "evidence": [...]
}
```

**工作过程**：
1. 准备模板数据
2. 使用Jinja2渲染report.md.j2
3. 生成格式化的Markdown报告

**输出**：
```python
{
    "report": "# Research Report: ...\n\n## Key Findings\n..."
}
```

### Agent 7: EVALUATE

**目的**：评估研究完整性

**输入**：
```python
{
    "evidence": [...],
    "report": "...",
    "research_questions": [...]
}
```

**工作过程**：
1. 检查证据数量和质量
2. 评估报告长度
3. 计算completeness_score
4. 识别研究gaps

**输出**：
```python
{
    "is_complete": true,
    "completeness_score": 0.85,
    "research_gaps": []
}
```

如果 `is_complete` 为 false 且迭代次数 < 3，会回到PLAN重新搜索。

## 🚀 现在运行

```bash
source venv/bin/activate

# 简单测试
python src/cli.py run "AI in healthcare"

# 复杂查询
python src/cli.py run "The Future of Quantum Computing: Explore the current limitations, potential breakthroughs, and the industries (like medicine or finance) that will be most revolutionized by it." -o quantum_report.md
```

## 📊 查看日志

```bash
# 查看审计日志
cat src/data/runs/audit.ndjson | tail -20

# 查看特定运行的证据
ls src/data/runs/*_evidence.jsonl

# 查看生成的报告
ls src/data/runs/*_report.md
```

## 🐛 Debug模式

运行详细的agent调试：
```bash
python debug_agents.py
```

这会显示：
- LLM实际响应内容
- 每个agent的输入输出
- 解析过程
- 错误信息

## 📈 监控Agent运行

```python
from src.agents.observability import get_agent_metrics

# 获取指标
metrics = get_agent_metrics()
print(metrics)
```

输出：
```python
{
    'total_events': 42,
    'by_agent': {
        'clarify': 2,
        'plan': 2,
        'acquire': 7,
        'score': 15,
        'align': 2,
        'synthesize': 2,
        'evaluate': 2
    },
    'by_event_type': {
        'start': 7,
        'complete': 7,
        'search': 5,
        ...
    }
}
```

## ✅ 验证一切正常

运行这个命令，如果看到实际内容（不是0），说明修复成功：

```bash
python src/cli.py run "quantum computing" | grep "Sources Analyzed"
```

应该看到：
```
Sources Analyzed: 15  ← 不是 0！
```

现在你的项目应该能生成有实际内容的研究报告了！🎉
