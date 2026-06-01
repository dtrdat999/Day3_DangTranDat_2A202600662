# Individual Report: Lab 3 - Chatbot vs ReAct Agent

- **Student Name**: ĐẶNG TRẦN ĐẠT
- **Student ID**: 2A202600662
- **Date**: 2026-06-01

---

## I. Technical Contribution (15 Points)

### Modules Implemented

| Module | File | Description |
| :--- | :--- | :--- |
| Travel Tools | `src/tools/travel.py` | 3 mock API tools cho domain du lịch |
| Chatbot Baseline | `src/agent/chatbot.py` | Chatbot đơn giản không có tools |
| Agent v1 | `src/agent/agent.py` | ReAct loop cơ bản với JSON parsing |
| Agent v2 | `src/agent/agent_v2.py` | Cải tiến với retry logic + telemetry + few-shot prompt |
| Evaluation | `run_evaluation.py` | Script so sánh tự động 3 hệ thống |
| OpenRouter Provider | `src/core/openrouter_provider.py` | Tích hợp OpenRouter, fix lỗi 402 Token Limit |
| Web UI & Streaming | `app.py`, `templates/`, `static/` | Xây dựng giao diện Flask, tích hợp SSE Stream hiển thị Thought Process |

### Code Highlights

**1. Vòng lặp ReAct (agent.py, lines 61-114)**:
```python
while steps < self.max_steps:
    result = self.llm.generate(current_prompt, system_prompt=self.get_system_prompt())
    if isinstance(result, dict):
        result = result.get("content", "")

    # Check for Final Answer
    if "Final Answer:" in result:
        final_answer = result.split("Final Answer:", 1)[1].strip()
        return final_answer

    # Parse Action JSON
    action_match = re.search(r'```json\s*(\{.*?\})\s*```', result, re.DOTALL)
    # ... execute tool and append Observation
```

**2. Dynamic Tool Execution (agent.py, lines 119-134)**:
```python
def _execute_tool(self, tool_name: str, args: dict) -> str:
    for tool in self.tools:
        if tool['name'] == tool_name:
            func = tool['function']
            return func(**args)
    return f"Error: Tool '{tool_name}' not found. (Hallucination Error)"
```

**3. Tool Design với Type Safety (travel.py, lines 29-48)**:
```python
def find_hotels(location: str, max_budget_vnd: int) -> str:
    try:
        max_budget_vnd = int(max_budget_vnd)
    except (ValueError, TypeError):
        return json.dumps({"error": "max_budget_vnd must be an integer"})
    # ... filter hotels by budget
```

### How My Code Interacts with the ReAct Loop

1. `get_travel_tools()` cung cấp danh sách tools (tên, mô tả, con trỏ hàm) cho Agent.
2. Agent nhúng tool descriptions vào System Prompt → LLM biết tools nào tồn tại.
3. Khi LLM output `Action: {"tool": "search_flights", "args": {...}}`, Agent parse JSON và gọi `_execute_tool()`.
4. `_execute_tool()` tìm hàm Python tương ứng trong danh sách tools và gọi `func(**args)`.
5. Kết quả tool trả về được gán vào `Observation` → nối vào prompt → LLM tiếp tục suy luận.

---

## II. Debugging Case Study (10 Points)

### Problem Description

Khi chạy `run_travel_agent.py` lần đầu, chương trình crash với lỗi:
```
NameError: name 'json' is not defined
    except json.JSONDecodeError as e:
           ^^^^
```

### Log Source

File `logs/2026-06-01.log` ghi nhận:
```json
{
  "timestamp": "2026-06-01T04:42:00Z",
  "event": "AGENT_START",
  "data": {"input": "Tôi muốn đi từ Hà Nội...", "model": "qwen3.7-max"}
}
```
Sau đó không có thêm log nào → chương trình crash trước khi kịp log step đầu tiên.

### Diagnosis

**Nguyên nhân gốc (Root Cause):** File `agent.py` sử dụng `json.loads()` và `json.JSONDecodeError` nhưng **không import module `json`** ở đầu file. Đây là lỗi ở tầng code Python, không phải lỗi LLM.

**Tại sao lỗi này xảy ra?** Khi xây dựng skeleton ban đầu, file chỉ import `os`, `re`, và `typing`. Khi thêm logic parse JSON trong vòng lặp ReAct, developer quên thêm `import json`.

### Solution

Thêm `import json` vào dòng 3 của `agent.py`:
```python
import os
import re
import json  # ← FIX: Added missing import
from typing import List, Dict, Any, Optional
```

Ngoài ra, phát hiện thêm một vấn đề: `self.llm.generate()` trả về một `dict` (chứa `content`, `usage`, `latency_ms`), nhưng code gốc gán trực tiếp kết quả vào biến `result` rồi dùng `re.search()` trên đó. Fix bằng cách:
```python
result = self.llm.generate(current_prompt, system_prompt=self.get_system_prompt())
if isinstance(result, dict):
    result = result.get("content", "")  # ← Extract text content
```

**Bài học rút ra:** Luôn kiểm tra kiểu dữ liệu trả về của các hàm (đặc biệt khi dùng abstract interface/provider pattern). Telemetry log giúp xác định chính xác thời điểm crash.

---

## III. Personal Insights: Chatbot vs ReAct (10 Points)

### 1. Reasoning – Vai trò của khối `Thought`

Khối `Thought` buộc LLM phải **"suy nghĩ thành tiếng"** (chain-of-thought) trước khi hành động. Điều này giúp:
- **Phân rã bài toán**: Thay vì cố trả lời "tổng chi phí bay + khách sạn" trong một bước, LLM nhận ra cần gọi `search_flights` trước, rồi `find_hotels`, rồi mới tính toán.
- **Tự kiểm tra**: LLM có thể phát hiện "Mình chưa có thông tin thời tiết, cần gọi `check_weather` trước khi kết luận."

**So với Chatbot**: Chatbot nhận câu hỏi → trả lời ngay → thường bịa giá vé và tên khách sạn vì không có access vào dữ liệu thực.

### 2. Reliability – Khi nào Agent tệ hơn Chatbot?

Agent thực sự tệ hơn Chatbot trong các trường hợp:
- **Câu hỏi đơn giản**: "Du lịch Đà Nẵng nên ăn gì?" → Chatbot trả lời tốt từ kiến thức sẵn có, còn Agent mất thời gian cố gọi tool mà không tool nào phù hợp.
- **Latency-sensitive**: Agent mất 8-10 giây (gọi LLM 3-5 lần), Chatbot chỉ mất 2 giây (1 lần gọi). Trong production, user có thể bỏ đi.
- **Cost**: Agent tốn gấp 5-6 lần token so với Chatbot cho cùng một câu hỏi.

### 3. Observation – Feedback Loop thay đổi hành vi

Observation chính là cơ chế **"mắt"** của Agent. Nó cho phép LLM:
- **Phản ứng với lỗi**: Khi tool trả về `"Error: max_budget_vnd must be an integer"`, LLM ở bước tiếp theo tự sửa tham số từ `"1 triệu"` thành `1000000`.
- **Tích lũy context**: Mỗi Observation được nối vào prompt, giúp LLM "nhớ" kết quả các bước trước và tổng hợp ở Final Answer.
- **Self-correction**: Khi parse error xảy ra, error message trong Observation hướng dẫn LLM sửa format output ở bước tiếp theo.

Đây chính là sự khác biệt mang tính nền tảng: Chatbot là hệ thống **open-loop** (không có feedback), còn Agent là hệ thống **closed-loop** (có feedback từ môi trường).

---

## IV. Future Improvements (5 Points)

### Scalability
- **Async Tool Calls**: Sử dụng `asyncio` để gọi nhiều tools song song (VD: tìm chuyến bay và kiểm tra thời tiết cùng lúc thay vì tuần tự).
- **Tool Retrieval**: Khi có 100+ tools, dùng Vector DB (ChromaDB) để embedding tool descriptions và chỉ inject top-5 tools phù hợp nhất vào prompt, giảm token count.
- **Multi-Agent**: Tách thành nhiều agent chuyên biệt (FlightAgent, HotelAgent, WeatherAgent) phối hợp qua một OrchestratorAgent.

### Safety
- **Supervisor LLM**: Thêm một LLM thứ hai đóng vai "giám sát viên" kiểm tra output của Agent trước khi trả về user (ngăn hallucination, nội dung không phù hợp).
- **Input Sanitization**: Validate tham số tool trước khi execute (ngăn prompt injection qua tool arguments).
- **Budget Guardrails**: Đặt giới hạn token/cost tối đa cho mỗi session, tự động dừng khi vượt ngưỡng.

### Performance
- **Caching**: Cache kết quả tool calls (VD: thời tiết cùng location + date không cần gọi lại).
- **Streaming**: Sử dụng streaming response để giảm Time-to-First-Token (TTFT), cải thiện UX.
- **Fine-tuning**: Fine-tune một model nhỏ hơn (VD: Phi-3) chuyên cho task travel planning để giảm latency và cost, thay vì dùng model tổng quát lớn.

### Production Integration
- **Real APIs**: Kết nối API thật từ Traveloka, Booking.com, OpenWeatherMap thay vì mock data.
- **RAG Pipeline**: Tích hợp Retrieval-Augmented Generation để agent truy xuất thông tin cập nhật từ knowledge base (VD: chính sách visa, review khách sạn).
- **Monitoring Dashboard**: Deploy Grafana + Prometheus để theo dõi real-time: error rate, latency P50/P99, token usage per user.

---

