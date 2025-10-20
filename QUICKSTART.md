# 快速开始指南

## 1. 环境准备

### 使用自动安装脚本（推荐）

```bash
cd deep-research-agent-v2
chmod +x setup.sh
./setup.sh
```

### 手动安装

```bash
cd deep-research-agent-v2

# 创建虚拟环境
python3 -m venv venv

# 激活虚拟环境
source venv/bin/activate  # macOS/Linux
# 或
.\venv\Scripts\activate   # Windows

# 安装依赖
pip install --upgrade pip
pip install -e .
pip install -e ".[dev]"  # 开发依赖（可选）
```

## 2. 配置环境变量

```bash
# 复制环境变量模板
cp .env.example .env

# 编辑 .env 文件，添加你的 API Key
# ANTHROPIC_API_KEY=your_actual_api_key_here
```

获取 API Key：https://console.anthropic.com/

## 3. 运行项目

### 方式 1：直接运行 Python 模块

```bash
# 确保虚拟环境已激活
source venv/bin/activate

# 运行研究查询
python src/cli.py run "量子计算的最新发展是什么？"

# 查看帮助
python src/cli.py --help
```

### 方式 2：使用安装的命令（需要先 pip install -e .）

```bash
# 运行研究
research run "人工智能在医疗领域的应用"

# 保存报告到文件
research run "区块链技术的最新趋势" -o report.md

# 查看缓存统计
research cache stats

# 清空缓存
research cache clear
```

## 4. 运行测试

```bash
# 运行所有测试
pytest

# 运行特定测试文件
pytest tests/test_tools.py

# 显示详细输出
pytest -v

# 跳过慢速测试
pytest -m "not slow"
```

## 5. 常见问题

### 问题：ModuleNotFoundError

**解决**：确保虚拟环境已激活，并且已运行 `pip install -e .`

### 问题：ANTHROPIC_API_KEY not set

**解决**：检查 `.env` 文件是否存在且包含正确的 API Key

### 问题：网络错误或搜索失败

**解决**：
- 检查网络连接
- 某些搜索可能受限于地区或速率限制
- 可以清空缓存重试：`research cache clear`

## 6. 项目结构概览

```
src/
├── agents/       # 9个专业化代理（clarify, plan, acquire等）
├── core/         # 核心工具（LLM, cache, tools等）
├── pipelines/    # LangGraph 编排
├── templates/    # 报告模板
└── data/         # 运行数据和缓存
```

## 7. 开发提示

### 修改报告模板

编辑 `src/templates/report.md.j2` 来自定义报告格式

### 调整评分标准

修改 `src/core/scoring.py` 中的评分逻辑

### 添加新的搜索源

在 `src/core/tools.py` 中添加新的搜索函数

### 查看运行日志

```bash
# 所有运行的审计日志
cat src/data/runs/audit.ndjson

# 特定运行的证据
cat src/data/runs/{run_id}_evidence.jsonl

# 生成的报告
cat src/data/runs/{run_id}_report.md
```

## 8. 下一步

- 阅读 `README.md` 了解完整功能
- 查看 `src/agents/` 了解各个代理的职责
- 运行 `pytest` 熟悉测试套件
- 开始研究你感兴趣的话题！
