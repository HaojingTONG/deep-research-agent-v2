# 项目修复和Agent工作流程总结

## 🎯 你的问题

你运行了项目，但得到了空报告：
```
Sources Analyzed: 0                      ← 问题！
Average Evidence Quality: 0.00/5.0       ← 问题！
Key Findings: (空)                        ← 问题！
```

## ✅ 已修复

现在项目可以正常工作并生成有内容的报告了！

### 修复的3个主要问题：

1. **Agent响应解析** - Agent没有解析LLM的响应
   - ✅ clarify_node 现在提取研究问题
   - ✅ plan_node 现在提取搜索查询
   - ✅ align_node 现在执行去重
   - ✅ evaluate_node 现在计算完整度

2. **Fallback逻辑** - 如果解析失败有默认行为
   - ✅ 所有agent都有fallback逻辑

3. **结构化提示** - LLM提示更清晰
   - ✅ 使用明确的格式要求

## 📊 Agent工作流程可视化

### 快速查看

```bash
source venv/bin/activate
python visualize_workflow.py
```

### 完整流程

```
用户输入
  ↓
CLARIFY    → 生成3-5个研究问题
  ↓
PLAN       → 生成5-7个搜索查询
  ↓
ACQUIRE    → 搜索并抓取 (10-25个sources)
  ↓
SCORE      → 评分 (0-5), 过滤 score < 2
  ↓
ALIGN      → URL去重
  ↓
SYNTHESIZE → 使用Jinja2生成报告
  ↓
EVALUATE   → 评估完整性
  ↓
完成 or 继续 (最多3次迭代)
```

## 🔧 如何使用

### 1. 可视化workflow

```bash
python visualize_workflow.py
```

### 2. 测试修复

```bash
python test_agents_fixed.py
```

应该看到：
```
[1/3] CLARIFY AGENT
  Research Questions (3): ✅
[2/3] PLAN AGENT
  Search Queries (5): ✅
[3/3] ACQUIRE AGENT
  Evidence Items: 10+ ✅

🎉 SUCCESS!
```

### 3. 运行完整查询

```bash
python src/cli.py run "量子计算的最新突破" -o report.md
```

### 4. 查看结果

```bash
# 查看报告
cat report.md | head -50

# 查看统计
grep "Sources Analyzed" report.md
# 应该显示: Sources Analyzed: 15 (不是0!)
```

## 📚 详细文档

已创建的文档：

1. **UNDERSTANDING_AGENTS.md** - Agent工作详解（中文）
   - 每个agent的输入输出
   - 完整的流程图
   - 修复的详细说明

2. **AGENT_WORKFLOW_GUIDE.md** - 完整指南
   - Agent详细工作过程
   - 如何调试
   - 如何查看日志

3. **visualize_workflow.py** - 可视化工具
   - ASCII art workflow
   - Mermaid diagram
   - Agent详情

4. **debug_agents.py** - 调试工具
   - 测试单个agent
   - 查看LLM响应
   - 诊断问题

5. **test_agents_fixed.py** - 测试脚本
   - 验证修复
   - 端到端测试

## 🎨 Workflow可视化

如果你想要图形化的workflow（使用IPython）：

```python
from IPython.display import Image
from src.pipelines.graph import create_research_graph

graph = create_research_graph()

# 需要安装 pygraphviz
# pip install pygraphviz
Image(graph.get_graph().draw_png())
```

或者使用Mermaid（在线可视化）：
```bash
python visualize_workflow.py | grep -A 100 "Mermaid Diagram"
# 复制输出到 https://mermaid.live/
```

## 🔍 理解每个Agent

### CLARIFY (src/agents/clarify.py)

**做什么**：细化模糊主题为具体问题

**输入**：
```python
{
  "topic": "量子计算的未来"
}
```

**输出**：
```python
{
  "clarified_topic": "量子计算的最新突破、限制和行业应用",
  "research_questions": [
    "当前的技术限制是什么？",
    "最近有哪些突破？",
    "对医疗行业的影响？"
  ]
}
```

**修复**：添加了结构化提示和响应解析

### PLAN (src/agents/plan.py)

**做什么**：生成搜索查询

**输入**：clarified_topic + research_questions

**输出**：
```python
{
  "search_queries": [
    "quantum computing breakthrough 2024",
    "quantum computer limitations",
    "quantum medicine applications",
    "quantum finance impact",
    "quantum cryptography"
  ],
  "research_strategy": "Focus on recent peer-reviewed..."
}
```

**修复**：解析搜索查询列表

### ACQUIRE (src/agents/acquire.py)

**做什么**：搜索和爬取内容

**输入**：search_queries

**输出**：
```python
{
  "evidence": [
    {
      "query": "quantum computing breakthrough 2024",
      "url": "https://...",
      "title": "Major Breakthrough...",
      "content": "Full text... (2000+ chars)",
      "score": null
    },
    // ... 10-25 items
  ]
}
```

**工作过程**：
- 5个查询 × 5个结果/查询 = 25个URLs
- 并行抓取所有URLs
- 使用Trafilatura提取内容

### SCORE (src/agents/score.py)

**做什么**：评分evidence quality

**输入**：evidence[] (无score)

**输出**：evidence[] (有score, 过滤 < 2)

**评分标准**：
- 相关性: 0-2分
- 可信度: 0-2分
- 质量: 0-1分

### ALIGN (src/agents/align.py)

**做什么**：去重和冲突解决

**输入**：evidence[] (有score)

**输出**：evidence[] (去重后)

**修复**：实现了简单的URL去重

### SYNTHESIZE (src/agents/synthesize.py)

**做什么**：生成报告

**输入**：evidence[], topic, questions

**输出**：report (markdown)

**使用**：Jinja2模板 (src/templates/report.md.j2)

### EVALUATE (src/agents/evaluate.py)

**做什么**：评估完整性

**输入**：evidence[], report, questions

**输出**：
```python
{
  "is_complete": true/false,
  "completeness_score": 0.0-1.0,
  "research_gaps": []
}
```

**修复**：使用启发式规则评估

## 🐛 调试技巧

### 查看agent输出

```bash
# 查看audit日志
tail -50 src/data/runs/audit.ndjson

# 过滤特定agent
grep "clarify" src/data/runs/audit.ndjson

# 查看完整事件
cat src/data/runs/audit.ndjson | python -m json.tool
```

### 查看生成的文件

```bash
# 列出所有运行
ls src/data/runs/

# 查看evidence
cat src/data/runs/*_evidence.jsonl | python -m json.tool

# 查看report
cat src/data/runs/*_report.md
```

### 测试单个agent

```bash
python debug_agents.py
```

## 📈 性能和质量

运行后，你应该看到：

```
Sources Analyzed: 10-25        ← 不是0!
Average Evidence Quality: 3.0-4.5/5.0  ← 不是0.00!
High-Quality Sources (≥4.0): 5-10
```

## ✨ 下一步

### 运行你的查询

```bash
python src/cli.py run "The Future of Quantum Computing: Explore the current limitations, potential breakthroughs, and the industries (like medicine or finance) that will be most revolutionized by it." -o quantum_report.md
```

### 查看结果

```bash
cat quantum_report.md
```

### 如果还有问题

```bash
# 1. 运行测试
python test_agents_fixed.py

# 2. 查看日志
tail -100 src/data/runs/audit.ndjson

# 3. 调试agent
python debug_agents.py
```

## 🎉 总结

所有agent现在都：
- ✅ 正确解析LLM响应
- ✅ 生成实际内容
- ✅ 有fallback逻辑
- ✅ 使用结构化提示

你的研究报告现在会包含：
- ✅ 实际的研究内容
- ✅ 10-25个来源
- ✅ 质量评分
- ✅ 详细的发现

项目已经完全可用！🚀
