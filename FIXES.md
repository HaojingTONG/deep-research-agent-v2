# 修复记录

## 修复 1: DuckDuckGo Search API 兼容性

### 问题
```
ImportError: cannot import name 'AsyncDDGS' from 'duckduckgo_search'
```

### 原因
`duckduckgo-search` 库在 v8.x 版本中移除了 `AsyncDDGS` 类，现在只提供同步的 `DDGS` API。

### 解决方案
**文件**: `src/core/tools.py`

修改前:
```python
from duckduckgo_search import AsyncDDGS

async def ddg_search(query: str, max_results: int = 10):
    async with AsyncDDGS() as ddgs:
        async for result in ddgs.text(query, max_results=max_results):
            # ...
```

修改后:
```python
from duckduckgo_search import DDGS

def _ddg_search_sync(query: str, max_results: int = 10):
    with DDGS() as ddgs:
        for result in ddgs.text(query, max_results=max_results):
            # ...

async def ddg_search(query: str, max_results: int = 10):
    # Use asyncio.to_thread to wrap sync function
    results = await asyncio.to_thread(_ddg_search_sync, query, max_results)
    return results
```

**关键点**:
- 使用 `asyncio.to_thread()` 将同步函数包装为异步
- 保持接口向后兼容（仍然是 async 函数）

---

## 修复 2: LangGraph 状态管理

### 问题
```
AttributeError: 'dict' object has no attribute 'evidence'
```

### 原因
LangGraph 内部使用字典来传递状态，而不是 Pydantic 模型实例。代码中使用了对象属性访问（`state.evidence`），但实际上 `state` 是一个字典。

### 解决方案

#### 1. 修改状态定义

**文件**: `src/pipelines/graph.py`

修改前:
```python
from ..core.state import ResearchState

def create_research_graph():
    workflow = StateGraph(ResearchState)
```

修改后:
```python
from typing import TypedDict

class ResearchGraphState(TypedDict, total=False):
    topic: str
    evidence: list[dict]
    # ... other fields

def create_research_graph():
    workflow = StateGraph(ResearchGraphState)
```

#### 2. 修改所有 Agent 节点

将所有 agent 函数中的对象属性访问改为字典访问：

**修改前**:
```python
async def score_node(state: ResearchState) -> dict[str, Any]:
    evidence = state.evidence
    topic = state.clarified_topic
```

**修改后**:
```python
async def score_node(state: dict) -> dict[str, Any]:
    evidence = state.get("evidence", [])
    topic = state.get("clarified_topic", "")
```

#### 3. 修改状态初始化

**文件**: `src/pipelines/runner.py`

修改前:
```python
initial_state = ResearchState(topic=topic, run_id=run_id)
```

修改后:
```python
initial_state = {
    "topic": topic,
    "run_id": run_id,
    "evidence": [],
    "research_questions": [],
    # ... other fields
}
```

#### 4. 修改状态访问

修改后:
```python
final_state = await graph.ainvoke(initial_state)
evidence = final_state.get("evidence", [])
report = final_state.get("report")
```

### 受影响的文件
- ✅ `src/agents/clarify.py`
- ✅ `src/agents/plan.py`
- ✅ `src/agents/acquire.py`
- ✅ `src/agents/score.py`
- ✅ `src/agents/align.py`
- ✅ `src/agents/synthesize.py`
- ✅ `src/agents/evaluate.py`
- ✅ `src/agents/recover.py`
- ✅ `src/agents/route.py`
- ✅ `src/pipelines/graph.py`
- ✅ `src/pipelines/runner.py`

---

## 验证修复

运行快速测试:
```bash
python test_quick.py
```

所有测试应该通过:
```
✅ All 5 tests passed!
🎉 Project is working correctly!
```

现在可以运行完整的研究查询:
```bash
source venv/bin/activate
python src/cli.py run "Your research question"
```

---

## 经验总结

### LangGraph 状态管理最佳实践

1. **使用 TypedDict 而不是 Pydantic BaseModel**
   ```python
   class MyState(TypedDict):
       field1: str
       field2: list[dict]
   ```

2. **使用字典访问而不是属性访问**
   ```python
   # ✅ 正确
   value = state.get("field_name", default_value)

   # ❌ 错误
   value = state.field_name
   ```

3. **节点函数返回字典**
   ```python
   async def my_node(state: dict) -> dict[str, Any]:
       return {
           "field_name": new_value,
           "another_field": another_value,
       }
   ```

4. **安全访问嵌套数据**
   ```python
   # ✅ 正确
   evidence = state.get("evidence", [])
   for item in evidence:
       score = item.get("score", 0)

   # ❌ 错误
   for item in state.evidence:
       score = item["score"]  # 可能 KeyError
   ```

### 库版本兼容性

- **duckduckgo-search**: 使用 v8.1.1+，API 已经改变
- **LangGraph**: 使用 v1.0+，推荐 TypedDict 作为状态
- **Pydantic**: v2.0+ 仍然可用于数据验证，但不作为图状态

---

## 相关文档

- [LangGraph State Management](https://python.langchain.com/docs/langgraph/concepts/state)
- [DuckDuckGo Search API](https://github.com/deedy5/duckduckgo_search)
- [Python TypedDict](https://docs.python.org/3/library/typing.html#typing.TypedDict)
