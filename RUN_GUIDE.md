# 运行指南 - 解决卡住问题

## 🐛 问题：程序卡住了

你运行了：
```bash
python src/cli.py run "The Future of Quantum Computing..."
```

但程序卡在"Running research..."没有响应。

### 原因

可能的原因：
1. **搜索超时** - DuckDuckGo搜索API可能很慢或被限制
2. **网络问题** - 抓取网页内容时超时
3. **太多查询** - Plan agent生成了太多查询

## ✅ 已修复

我已经添加了：
1. ✅ **超时保护** - 每个搜索30秒超时，抓取60秒超时
2. ✅ **查询限制** - 最多5个查询
3. ✅ **进度显示** - 现在你可以看到每一步
4. ✅ **错误处理** - 失败时跳过而不是卡住

## 🚀 现在如何运行

### 步骤 1: 快速测试

首先测试搜索是否工作：

```bash
source venv/bin/activate
python test_single_query.py
```

应该看到：
```
Testing DuckDuckGo search...
Query: quantum computing
Searching...

✅ Found 3 results
```

如果看到错误或超时，说明网络有问题。

### 步骤 2: 运行简单查询

测试成功后，运行一个简单的查询：

```bash
python src/cli.py run "quantum computing" -o test_report.md
```

现在你应该看到进度：
```
🔍 CLARIFY: Analyzing research topic...
  ✓ Generated 3 research questions

📋 PLAN: Generating search queries...
  ✓ Generated 5 search queries

🌐 ACQUIRE: Executing 5 search queries...
  [1/5] Searching: quantum computing breakthrough...
      ✓ Found 5 results
      ✓ Fetched 4 pages successfully
  [2/5] Searching: quantum limitations...
      ✓ Found 5 results
      ✓ Fetched 5 pages successfully
  ...

⭐ SCORE: Evaluating 15 pieces of evidence...

✅ Research Complete!
```

### 步骤 3: 运行完整查询

如果简单查询工作了，再试复杂的：

```bash
python src/cli.py run "The Future of Quantum Computing: Explore the current limitations, potential breakthroughs, and the industries (like medicine or finance) that will be most revolutionized by it." -o quantum_report.md
```

## ⏱️ 预期时间

现在整个过程应该在 **3-5分钟** 内完成：

- CLARIFY: 5-10秒
- PLAN: 5-10秒
- ACQUIRE: 2-3分钟 (5 queries × ~30秒)
- SCORE: 30-60秒 (评分每个evidence)
- ALIGN: 5秒
- SYNTHESIZE: 5秒
- EVALUATE: 5秒

## 🔍 如果还是卡住

### 1. 检查网络

```bash
# 测试搜索
python test_single_query.py
```

### 2. 查看正在发生什么

在另一个终端查看日志：

```bash
# 实时查看audit日志
tail -f src/data/runs/audit.ndjson
```

### 3. 减少超时时间

编辑 `src/agents/acquire.py`：

```python
# Line 39: 减少搜索超时
timeout=15.0  # 从30改为15秒

# Line 66: 减少抓取超时
timeout=30.0  # 从60改为30秒
```

### 4. 进一步减少查询数

编辑 `src/agents/acquire.py`：

```python
# Line 26: 减少查询数
max_queries = 3  # 从5改为3
```

### 5. 使用缓存的测试

如果搜索很慢，可以用预设查询测试：

```python
# 编辑 src/agents/plan.py Line 90
# 添加预设查询用于测试
if not search_queries:
    search_queries = [
        "quantum computing",
        "quantum applications",
        "quantum breakthroughs"
    ]
```

## 📊 查看结果

运行完成后：

```bash
# 查看生成的报告
cat quantum_report.md | head -50

# 检查统计
grep "Sources Analyzed" quantum_report.md

# 查看所有运行的文件
ls -lh src/data/runs/
```

## ⚠️ 常见警告

### RuntimeWarning: duckduckgo_search renamed

这个警告可以忽略：
```
RuntimeWarning: This package (`duckduckgo_search`) has been renamed to `ddgs`!
```

这不会影响功能。如果想消除警告，可以：

```bash
pip uninstall duckduckgo-search
pip install ddgs
```

然后更新 `src/core/tools.py`:
```python
# 从 duckduckgo_search 改为 ddgs
from ddgs import DDGS
```

### 搜索没有结果

如果看到：
```
⚠️  No results found
```

可能的原因：
- DuckDuckGo 速率限制
- 查询太具体
- 网络问题

解决方案：
- 等几分钟再试
- 使用更通用的查询
- 检查网络连接

## 🎯 成功标志

成功的运行应该显示：

```
Research Complete!

Run ID: abc123...
Evidence Count: 15
Completeness: 85.0%

Report:
# Research Report: ...

Sources Analyzed: 15        ← 不是 0!
Average Evidence Quality: 3.8/5.0    ← 不是 0.00!
```

## 🐛 调试命令

```bash
# 1. 测试搜索
python test_single_query.py

# 2. 测试agents
python test_agents_fixed.py

# 3. 查看日志
tail -100 src/data/runs/audit.ndjson | grep -E "acquire|error"

# 4. 检查缓存
python src/cli.py cache stats

# 5. 清空缓存重试
python src/cli.py cache clear
```

## 📚 相关文档

- **UNDERSTANDING_AGENTS.md** - Agent工作原理
- **AGENT_WORKFLOW_GUIDE.md** - 详细workflow
- **SUMMARY_CN.md** - 项目总结

## 💡 提示

1. **第一次运行很慢** - 因为没有缓存
2. **重复查询会快很多** - 使用缓存
3. **网络问题很常见** - 耐心等待或稍后重试
4. **进度显示很重要** - 如果没有进度，说明卡住了

现在试试运行吧！🚀
