"""
Chatbot Baseline Runner – Demonstrates the limitations of a simple LLM chatbot
on multi-step travel queries.
"""
import os
import sys
from dotenv import load_dotenv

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


def main():
    load_dotenv()

    provider_name = os.getenv("DEFAULT_PROVIDER", "gemini").lower()
    if provider_name == "openai":
        print("Using OpenAI Provider")
        llm = OpenAIProvider()
    elif provider_name == "openrouter":
        print("Using OpenRouter Provider")
        llm = OpenRouterProvider()
    else:
        print("Using Gemini Provider")
        llm = GeminiProvider()

    bot = Chatbot(llm)

    print("\n" + "=" * 50)
    print("💬 CHATBOT BASELINE (No Tools)")
    print("=" * 50)

    print("\nNhập 'quit' hoặc 'exit' để thoát.")
    
    while True:
        try:
            q = input("\n[User]: ")
            if q.lower().strip() in ['quit', 'exit']:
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


if __name__ == "__main__":
    main()
