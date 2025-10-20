# 使用示例

## 基本用法

### 1. 简单研究查询

```bash
# 激活虚拟环境
source venv/bin/activate

# 运行研究查询
python src/cli.py run "什么是量子计算？"
```

### 2. 保存报告到文件

```bash
python src/cli.py run "人工智能在医疗领域的应用" -o ai_healthcare_report.md
```

### 3. 复杂研究问题

```bash
python src/cli.py run "The Future of Quantum Computing: Explore the current limitations, potential breakthroughs, and the industries (like medicine or finance) that will be most revolutionized by it."
```

### 4. 指定运行 ID

```bash
# 使用自定义运行 ID（便于后续追踪）
python src/cli.py run "区块链技术的最新发展" --run-id blockchain-2025
```

### 5. 恢复之前的运行

```bash
# 恢复之前的研究
python src/cli.py resume blockchain-2025
```

## 缓存管理

### 查看缓存统计

```bash
python src/cli.py cache stats
```

输出示例：
```
Cache Statistics
Size: 45.32 MB
Items: 234
Limit: 1024.00 MB
```

### 清空缓存

```bash
python src/cli.py cache clear
```

## 高级用法

### 1. 作为 Python 模块使用

```python
import asyncio
from src.pipelines.runner import run

async def main():
    result = await run(topic="量子计算的应用")
    print(f"Run ID: {result['run_id']}")
    print(f"Evidence Count: {result['evidence_count']}")
    print(f"Completeness: {result['completeness_score']:.1%}")
    print("\nReport:\n", result['report'])

asyncio.run(main())
```

### 2. 同步方式使用

```python
from src.pipelines.runner import run_sync

result = run_sync(topic="人工智能的未来")
print(result['report'])
```

### 3. 访问运行数据

```python
from src.core.logging import load_run_data

# 加载特定运行的数据
data = load_run_data("your-run-id")

print(f"Evidence items: {len(data['evidence'])}")
print(f"Report: {data['report'][:500]}...")
print(f"Events: {len(data['events'])}")
```

### 4. 自定义模板

编辑 `src/templates/report.md.j2` 来自定义报告格式：

```jinja2
# {{ topic }}

## 摘要
这是关于 {{ topic }} 的研究报告。

{% for item in evidence %}
### 来源 {{ loop.index }}
- **评分**: {{ item.score }}/5.0
- **URL**: {{ item.url }}
- **内容**: {{ item.content[:200] }}...
{% endfor %}
```

### 5. 直接使用核心工具

```python
import asyncio
from src.core.tools import ddg_search, fetch_url

async def search_example():
    # 搜索
    results = await ddg_search("Python programming", max_results=5)
    for r in results:
        print(f"{r['title']}: {r['url']}")

    # 获取内容
    if results:
        content = await fetch_url(results[0]['url'])
        print(f"\nContent preview: {content[:500]}")

asyncio.run(search_example())
```

## 研究场景示例

### 学术研究

```bash
python src/cli.py run "深度学习在计算机视觉领域的最新进展" -o dl_cv_research.md
```

### 市场调研

```bash
python src/cli.py run "电动汽车市场的发展趋势和主要玩家" -o ev_market_analysis.md
```

### 技术评估

```bash
python src/cli.py run "比较 Kubernetes 和 Docker Swarm 在生产环境中的优缺点" -o k8s_vs_swarm.md
```

### 政策分析

```bash
python src/cli.py run "全球主要国家的人工智能监管政策比较" -o ai_policy_analysis.md
```

## 最佳实践

### 1. 明确研究问题

❌ 模糊：
```bash
python src/cli.py run "AI"
```

✅ 清晰：
```bash
python src/cli.py run "人工智能在2024年的主要技术突破及其商业应用"
```

### 2. 使用运行 ID

```bash
# 便于追踪和恢复
python src/cli.py run "量子计算" --run-id quantum-research-$(date +%Y%m%d)
```

### 3. 定期清理缓存

```bash
# 清理旧的缓存数据（如果存储空间有限）
python src/cli.py cache clear
```

### 4. 保存重要报告

```bash
# 使用有意义的文件名
python src/cli.py run "Your topic" -o reports/$(date +%Y%m%d)_topic_name.md
```

## 故障排除

### 问题：搜索失败

```bash
# 清空缓存重试
python src/cli.py cache clear
python src/cli.py run "Your question"
```

### 问题：API 错误

检查 `.env` 文件中的 API Key 是否正确：
```bash
cat .env | grep ANTHROPIC_API_KEY
```

### 问题：网络超时

编辑 `.env` 增加超时时间（如果需要）或重试。

## 查看运行日志

```bash
# 查看所有审计日志
cat src/data/runs/audit.ndjson

# 查看最近的日志
tail -20 src/data/runs/audit.ndjson

# 查看特定运行的证据
cat src/data/runs/<run-id>_evidence.jsonl

# 查看生成的报告
cat src/data/runs/<run-id>_report.md
```

## 性能优化

### 使用缓存加速重复查询

缓存会自动保存：
- 搜索结果（24小时）
- 抓取的网页内容（24小时）

重复相同查询会直接使用缓存，大幅提升速度。

### 并行处理

系统会自动并行抓取多个 URL，无需手动配置。
