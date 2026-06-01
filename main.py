import os
import sys
from dotenv import load_dotenv

# Đảm bảo import được các module trong src/
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Configure console encoding to UTF-8 to prevent UnicodeEncodeError on Windows
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')

from src.core.gemini_provider import GeminiProvider
from src.core.openai_provider import OpenAIProvider
from src.core.openrouter_provider import OpenRouterProvider
from src.agent.chatbot import Chatbot
from src.agent.agent_v2 import ReActAgentV2
from src.tools.travel import get_travel_tools

def get_llm():
    provider_name = os.getenv("DEFAULT_PROVIDER", "gemini").lower()
    if provider_name == "openai":
        print("Using OpenAI Provider")
        return OpenAIProvider()
    elif provider_name == "openrouter":
        print("Using OpenRouter Provider")
        return OpenRouterProvider()
    else:
        print("Using Gemini Provider")
        return GeminiProvider()

def run_interactive_chatbot():
    llm = get_llm()
    bot = Chatbot(llm)
    
    print("\n" + "=" * 50)
    print("💬 CHẾ ĐỘ 1: CHATBOT BASELINE (Không có Tools)")
    print("=" * 50)
    print("⚠️ Chatbot này không gọi được API bên ngoài. Nó sẽ 'bịa' thông tin hoặc yêu cầu bạn tự tra cứu.")
    print("\nNhập 'quit' hoặc 'exit' để trở về Menu chính.")
    
    while True:
        try:
            q = input("\n[User (Chatbot)]: ")
            if q.lower().strip() in ['quit', 'exit', 'menu']:
                break
            if not q.strip():
                continue
                
            print("Chatbot is thinking...\n")
            answer = bot.chat(q)
            print(f"\n[Chatbot Answer]:\n{answer}")
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"Error: {e}")

def run_interactive_agent():
    llm = get_llm()
    tools = get_travel_tools()
    agent = ReActAgentV2(llm=llm, tools=tools, max_steps=7)
    
    print("\n" + "=" * 50)
    print("🚀 CHẾ ĐỘ 2: TRAVEL REACT AGENT (Có Tools API)")
    print("=" * 50)
    print("✅ Agent này có thể tra cứu API thời tiết, chuyến bay và google web search tự động.")
    print("\nNhập 'quit' hoặc 'exit' để trở về Menu chính.")
    
    while True:
        try:
            q = input("\n[User (Agent)]: ")
            if q.lower().strip() in ['quit', 'exit', 'menu']:
                break
            if not q.strip():
                continue
                
            print("Agent is thinking...\n")
            agent.total_tokens = 0
            answer = agent.run(q)
            print(f"\n✅ [Agent Final Answer]:\n{answer}")
            print(f"📊 Tokens used: {agent.total_tokens}")
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"Error: {e}")

def main():
    load_dotenv()
    while True:
        print("\n" + "🌟" * 25)
        print("   TRAVEL AI SYSTEM - MAIN MENU")
        print("🌟" * 25)
        print("1. Chạy AI Chatbot (Không tích hợp công cụ, phụ thuộc hoàn toàn vào Data Gen của OpenRouter/LLM)")
        print("2. Chạy AI Agent (Tích hợp API: Google Flights, Thời tiết, Web Search)")
        print("3. Thoát hệ thống")
        
        choice = input("\n👉 Vui lòng chọn chế độ (1/2/3): ").strip()
        
        if choice == '1':
            run_interactive_chatbot()
        elif choice == '2':
            run_interactive_agent()
        elif choice == '3' or choice.lower() in ['quit', 'exit']:
            print("Tạm biệt! Hẹn gặp lại.")
            break
        else:
            print("❌ Lựa chọn không hợp lệ, vui lòng chọn 1, 2 hoặc 3.")

if __name__ == "__main__":
    main()
