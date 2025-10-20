# 搜索修复说明

## 🐛 问题：所有搜索返回 "No results found"

### 症状

```
[1/5] Searching: quantum mechanics principles qubits superposition ...
    ⚠️  No results found
[2/5] Searching: quantum computing scalability challenges decoheren...
    ⚠️  No results found
```

## 🔍 根本原因

**查询太长了！**

DuckDuckGo不喜欢超长的搜索查询。当查询超过60个字符时，通常返回0结果。

### 验证

```bash
# 短查询 ✅
"quantum computing" → 3 results

# 长查询 ❌
"quantum mechanics principles qubits superposition entanglement" → 0 results
```

## ✅ 修复内容

### 1. 修改Plan Agent提示 (src/agents/plan.py:27-53)

**修复前**：
```python
prompt = """...
Generate 5-7 diverse, specific search queries...
"""
```

**修复后**：
```python
prompt = """...
IMPORTANT: Each query must be SHORT (3-6 words maximum).

Generate 5 SHORT, diverse search queries. Examples of GOOD queries:
- "quantum computing basics"
- "quantum computer applications"

BAD queries (too long):
- "quantum mechanics principles qubits superposition entanglement"
"""
```

### 2. 添加查询截断 (src/agents/plan.py:101-113)

```python
# Truncate long queries (DuckDuckGo doesn't like long queries)
max_query_length = 60  # Maximum 60 characters
for query in search_queries:
    if len(query) > max_query_length:
        truncated = query[:max_query_length].rsplit(' ', 1)[0]
        print(f"  ⚠️  Truncated long query: {query[:40]}... → {truncated}")
```

### 3. 添加搜索延迟 (src/core/tools.py:26-27)

```python
# Add small delay to avoid rate limiting
time.sleep(0.5)
```

### 4. 使用全球区域 (src/core/tools.py:32)

```python
# Use region='wt-wt' for worldwide results
for result in ddgs.text(query, max_results=max_results, region='wt-wt'):
```

## 🧪 验证修复

运行测试：

```bash
python test_search_fix.py
```

应该看到：

```
Generated 5 queries:
  1. [34 chars] ✅ quantum computing basics explained
  2. [36 chars] ✅ quantum computer current limitations
  3. [41 chars] ✅ quantum computing real world applications
  4. [44 chars] ✅ qubits superposition entanglement principles
  5. [30 chars] ✅ quantum vs classical computing

Testing actual DuckDuckGo searches
Searching: 'quantum computing'...
  ✅ Found 3 results

✅ ALL TESTS PASSED!
```

## 🚀 现在运行

```bash
source venv/bin/activate
python src/cli.py run "quantum computing" -o test.md
```

应该看到：

```
📋 PLAN: Generating search queries...
  ✓ Generated 5 search queries

🌐 ACQUIRE: Executing 5 search queries...
  [1/5] Searching: quantum computing basics...
      ✓ Found 5 results
      ✓ Fetched 4 pages successfully
  [2/5] Searching: quantum applications...
      ✓ Found 3 results
      ✓ Fetched 3 pages successfully
```

## ⚠️ 注意事项

### 1. 仍然可能有0结果

即使查询很短，有时仍然会返回0结果，原因：

- **DuckDuckGo限流** - 太多请求会被临时限制
- **网络问题** - 连接不稳定
- **地理限制** - 某些地区可能受限

**解决方案**：
- 等几分钟再试
- 使用VPN
- 使用不同的查询

### 2. RuntimeWarning可以忽略

这个警告不影响功能：
```
RuntimeWarning: This package (`duckduckgo_search`) has been renamed to `ddgs`!
```

可选修复：
```bash
pip uninstall duckduckgo-search
pip install ddgs
# 然后更新 src/core/tools.py:8
# from ddgs import DDGS
```

### 3. 缓存帮助避免限流

第二次运行相同查询会使用缓存，不会真正搜索：

```bash
# 第一次：真正搜索
python src/cli.py run "quantum computing"

# 第二次：使用缓存，立即返回
python src/cli.py run "quantum computing"
```

## 📊 性能优化

### 当前配置

```python
# src/agents/acquire.py:26
max_queries = 5  # 最多5个查询

# src/agents/acquire.py:39
timeout=30.0  # 每个搜索30秒超时

# src/core/tools.py:27
time.sleep(0.5)  # 0.5秒延迟
```

### 如果仍然很慢

减少查询数：
```python
# src/agents/acquire.py:26
max_queries = 3  # 改为3个查询
```

减少超时：
```python
# src/agents/acquire.py:39
timeout=15.0  # 改为15秒
```

减少延迟（风险：可能被限流）：
```python
# src/core/tools.py:27
time.sleep(0.2)  # 改为0.2秒
```

## 🎯 预期结果

修复后，你应该看到：

```
Sources Analyzed: 10-15      ← 不再是 0!
Average Evidence Quality: 3.5-4.0/5.0
High-Quality Sources (≥4.0): 5-8
```

## 🐛 如果还是不行

### 1. 检查网络

```bash
# 测试基本搜索
python -c "
import asyncio
from src.core.tools import ddg_search
results = asyncio.run(ddg_search('test', max_results=1))
print(f'Results: {len(results)}')
"
```

### 2. 清空缓存

```bash
python src/cli.py cache clear
```

### 3. 手动测试查询

```bash
# 在浏览器中测试
# https://duckduckgo.com/?q=quantum+computing
```

### 4. 使用备选方案

如果DuckDuckGo持续不工作，可以考虑：
- 等待几小时/天再试
- 使用VPN更换IP
- （高级）集成其他搜索API（Google, Bing等）

## ✅ 总结

修复后的改进：

✅ **查询长度限制** - 最多60字符
✅ **自动截断** - 超长查询自动缩短
✅ **搜索延迟** - 避免限流
✅ **全球区域** - 更多结果
✅ **更好的提示** - LLM生成短查询

现在可以正常使用了！🎉
