# ✈️ Travel AI Assistant: Chatbot vs ReAct Agent

Dự án này là sản phẩm thực hành (Lab 3) của môn học Agentic AI. Trọng tâm của dự án là xây dựng và so sánh sự khác biệt giữa một **LLM Chatbot truyền thống** (chỉ có khả năng sinh văn bản dựa trên prompt) và một **ReAct Agent nâng cao** (có khả năng suy luận, tương tác với API thực tế và xử lý lỗi tự động).

**Thực hiện bởi:** Đặng Trần Đạt (Nhóm Travel AI Team)

---

## 🌟 Các tính năng nổi bật

1. **Kiến trúc ReAct (Reasoning and Acting):**
   - Vòng lặp khép kín: `Thought` (Suy luận) -> `Action` (Gọi API) -> `Observation` (Nhận kết quả) -> `Final Answer`.
   - **Tự động sửa lỗi (Self-correction):** Agent (v2) được trang bị cơ chế tự động thử lại (retry) khi gặp lỗi parse JSON hoặc lỗi từ API.

   **Sơ đồ Workflow (ReAct Streaming Architecture):**
   ```mermaid
   sequenceDiagram
       participant User
       participant WebUI as Web Interface
       participant Agent as ReAct Agent
       participant LLM as OpenRouter (LLM)
       participant Tools as Mock APIs

       User->>WebUI: Gửi yêu cầu du lịch đa bước
       WebUI->>Agent: Gọi API /api/stream_chat
       
       loop ReAct Loop (Tối đa 7 bước)
           Agent->>LLM: Gửi Prompt (Context + Tools)
           LLM-->>Agent: Trả về `Thought` + `Action` (JSON)
           Agent-->>WebUI: [SSE Stream] 🧠 Hiển thị Thought
           Agent-->>WebUI: [SSE Stream] 🔧 Hiển thị Action
           
           Agent->>Tools: Thực thi hàm Python cục bộ
           Tools-->>Agent: Trả về dữ liệu (Observation)
           Agent-->>WebUI: [SSE Stream] 👁️ Hiển thị Observation
       end
       
       Agent->>LLM: Cung cấp đủ thông tin, yêu cầu tổng hợp
       LLM-->>Agent: Trả về `Final Answer`
       Agent-->>WebUI: [SSE Stream] ✅ Trả kết quả cuối
       WebUI-->>User: Cập nhật giao diện hoàn chỉnh
   ```

2. **Hệ thống Công cụ (Tools API):**
   - 🌤️ `check_weather`: API thời tiết thực tế từ Open-Meteo.
   - 🛫 `search_flights`: API tra cứu vé máy bay Google Flights.
   - 🔍 `web_search`: Công cụ cào dữ liệu qua DuckDuckGo.
3. **Giao diện Web Hiện đại (Local Web UI):**
   - Xây dựng bằng Flask + Vanilla JS/CSS.
   - Giao diện Dark Mode & Glassmorphism cực kỳ bắt mắt.
   - Hỗ trợ công tắc gạt (Toggle Switch) chuyển đổi qua lại giữa Chatbot và Agent.
4. **Hỗ trợ Đa Nền tảng LLM:**
   - Tích hợp chuẩn giao tiếp với **OpenRouter** (hỗ trợ hàng trăm mô hình từ OpenAI, Anthropic, Google, v.v.), **Gemini API** trực tiếp, và cả **Local LLM** (qua llama-cpp) ().
5. **Telemetry & Tracking:**
   - Tự động ghi log toàn bộ quá trình suy luận, tính toán tổng thời gian phản hồi (Latency) và đếm số Token đã sử dụng.

---

## 🚀 Hướng dẫn Cài đặt & Chạy dự án

### 1. Cài đặt Môi trường
Cài đặt các thư viện bắt buộc từ file `requirements.txt`:
```bash
pip install -r requirements.txt
```

### 2. Thiết lập API Keys
Tạo một file `.env` ở thư mục gốc (hoặc copy từ `.env.example`). Điền API key của OpenRouter (hoặc Gemini/OpenAI):
```env
OPENROUTER_API_KEY=your_openrouter_key_here
DEFAULT_PROVIDER=openrouter
DEFAULT_MODEL=google/gemini-2.5-flash
```

### 3. Chạy Ứng dụng

Dự án cung cấp 2 phương thức để trải nghiệm:

**👉 Phương thức 1: Sử dụng Giao diện Web (Khuyến nghị)**
Mở Terminal và chạy lệnh:
```bash
python app.py
```
Sau đó truy cập vào trình duyệt: `http://127.0.0.1:5000`

**👉 Phương thức 2: Tương tác qua Terminal (Console)**
Mở Terminal và chạy lệnh:
```bash
python main.py
```
Bạn sẽ thấy một Menu tương tác cho phép chọn chế độ Chatbot hoặc Agent trực tiếp trên dòng lệnh.

---

## 📊 Phân tích kết quả (Chatbot vs Agent)

Một báo cáo chi tiết (`GROUP_REPORT_Travel_AI_Team.md`) đã được đính kèm trong thư mục `report/group_report/`. Kết luận ngắn gọn:
- **Chatbot**: Phản hồi rất nhanh, nhưng mắc lỗi "ảo giác" (Hallucination) 100% khi được hỏi về dữ liệu thời gian thực (như giá vé, thời tiết ngày cụ thể).
- **Agent**: Tốn thời gian và chi phí token lớn hơn (vì phải suy luận qua nhiều bước), nhưng độ chính xác gần như tuyệt đối nhờ lấy dữ liệu thật từ các API.

*Happy Coding! Let's build agents that actually work.*
