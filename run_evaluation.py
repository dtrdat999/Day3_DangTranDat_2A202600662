"""
Evaluation Script – Compares Chatbot vs Agent v1 vs Agent v2 on the same test cases.
Outputs a summary table with latency, token usage, and correctness.
"""
import os
import sys
import time
import json

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Configure console encoding to UTF-8 to prevent UnicodeEncodeError on Windows
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')

from dotenv import load_dotenv
from src.core.gemini_provider import GeminiProvider
from src.core.openai_provider import OpenAIProvider
from src.core.openrouter_provider import OpenRouterProvider
from src.agent.chatbot import Chatbot
from src.agent.agent import ReActAgent
from src.agent.agent_v2 import ReActAgentV2
from src.tools.travel import get_travel_tools
from src.telemetry.logger import logger


# ------------------------------------------------------------------ #
#  Test cases
# ------------------------------------------------------------------ #
TEST_CASES = [
    {
        "id": 1,
        "type": "simple",
        "query": "Thời tiết ở Đà Nẵng ngày 15/10 như thế nào?",
        "expected_keyword": "mưa",
    },
    {
        "id": 2,
        "type": "multi-step",
        "query": (
            "Tôi muốn đi từ Hà Nội đến Đà Nẵng vào ngày 2024-10-15. "
            "Hãy tìm chuyến bay rẻ nhất và một khách sạn dưới 1000000 VNĐ/đêm."
        ),
        "expected_keyword": "Vietjet",
    },
    {
        "id": 3,
        "type": "multi-step",
        "query": (
            "Tìm cho tôi chuyến bay từ Hà Nội đến Đà Nẵng ngày 2024-10-15, "
            "kiểm tra thời tiết ở Đà Nẵng, tìm khách sạn dưới 900000 VNĐ, "
            "và tính tổng chi phí chuyến bay rẻ nhất + khách sạn."
        ),
        "expected_keyword": "tổng",
    },
]


def get_provider():
    load_dotenv()
    name = os.getenv("DEFAULT_PROVIDER", "gemini").lower()
    if name == "openai":
        return OpenAIProvider()
    elif name == "openrouter":
        return OpenRouterProvider()
    return GeminiProvider()


def run_chatbot(llm, query: str) -> dict:
    bot = Chatbot(llm)
    start = time.time()
    answer = bot.chat(query)
    elapsed = int((time.time() - start) * 1000)
    return {"answer": answer, "latency_ms": elapsed, "steps": 1}


def run_agent_v1(llm, query: str) -> dict:
    agent = ReActAgent(llm=llm, tools=get_travel_tools(), max_steps=7)
    start = time.time()
    answer = agent.run(query)
    elapsed = int((time.time() - start) * 1000)
    return {"answer": answer, "latency_ms": elapsed, "steps": "N/A"}


def run_agent_v2(llm, query: str) -> dict:
    agent = ReActAgentV2(llm=llm, tools=get_travel_tools(), max_steps=7)
    start = time.time()
    answer = agent.run(query)
    elapsed = int((time.time() - start) * 1000)
    return {"answer": answer, "latency_ms": elapsed, "steps": "N/A", "tokens": agent.total_tokens}


def check_answer(answer: str, keyword: str) -> str:
    if keyword.lower() in answer.lower():
        return "✅ PASS"
    return "❌ FAIL"


# ------------------------------------------------------------------ #
#  Main evaluation
# ------------------------------------------------------------------ #
def main():
    llm = get_provider()

    print("\n" + "=" * 70)
    print("📊  EVALUATION: Chatbot vs Agent v1 vs Agent v2")
    print("=" * 70)

    results = []

    for tc in TEST_CASES:
        print(f"\n{'─' * 70}")
        print(f"Test #{tc['id']} ({tc['type']}): {tc['query'][:80]}...")
        print(f"{'─' * 70}")

        # --- Chatbot ---
        print("\n🤖 [Chatbot] running...")
        cb = run_chatbot(llm, tc["query"])
        cb_status = check_answer(cb["answer"], tc["expected_keyword"])

        # --- Agent v1 ---
        print("\n🧠 [Agent v1] running...")
        a1 = run_agent_v1(llm, tc["query"])
        a1_status = check_answer(a1["answer"], tc["expected_keyword"])

        # --- Agent v2 ---
        print("\n🚀 [Agent v2] running...")
        a2 = run_agent_v2(llm, tc["query"])
        a2_status = check_answer(a2["answer"], tc["expected_keyword"])

        results.append({
            "id": tc["id"],
            "type": tc["type"],
            "chatbot": {"status": cb_status, "latency": cb["latency_ms"]},
            "agent_v1": {"status": a1_status, "latency": a1["latency_ms"]},
            "agent_v2": {"status": a2_status, "latency": a2["latency_ms"], "tokens": a2.get("tokens", 0)},
        })

    # ------------------------------------------------------------------ #
    #  Print summary table
    # ------------------------------------------------------------------ #
    print("\n\n" + "=" * 70)
    print("📋  RESULTS SUMMARY")
    print("=" * 70)
    print(f"{'#':<4} {'Type':<12} {'Chatbot':<18} {'Agent v1':<18} {'Agent v2':<18}")
    print("-" * 70)

    for r in results:
        cb_cell = f"{r['chatbot']['status']} {r['chatbot']['latency']}ms"
        a1_cell = f"{r['agent_v1']['status']} {r['agent_v1']['latency']}ms"
        a2_cell = f"{r['agent_v2']['status']} {r['agent_v2']['latency']}ms"
        print(f"{r['id']:<4} {r['type']:<12} {cb_cell:<18} {a1_cell:<18} {a2_cell:<18}")

    # Save results to JSON
    results_path = os.path.join("logs", "evaluation_results.json")
    os.makedirs("logs", exist_ok=True)
    with open(results_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"\n💾 Results saved to {results_path}")


if __name__ == "__main__":
    main()
