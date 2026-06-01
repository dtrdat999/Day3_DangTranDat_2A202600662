import os
import sys
from dotenv import load_dotenv

# Add project root to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Configure console encoding to UTF-8 to prevent UnicodeEncodeError on Windows
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')

from src.core.gemini_provider import GeminiProvider
from src.core.openai_provider import OpenAIProvider
from src.core.openrouter_provider import OpenRouterProvider
from src.agent.agent import ReActAgent
from src.tools.travel import get_travel_tools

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
        
    tools = get_travel_tools()
    
    agent = ReActAgent(llm=llm, tools=tools, max_steps=7)
    
    print("\n" + "="*50)
    print("🛫 TRAVEL REACT AGENT 🛬")
    print("="*50)
    
    print("\nNhập 'quit' hoặc 'exit' để thoát.")
    
    while True:
        try:
            user_request = input("\n[User]: ")
            if user_request.lower().strip() in ['quit', 'exit']:
                break
            if not user_request.strip():
                continue
                
            print("Agent is thinking...\n")
            final_answer = agent.run(user_request)
            
            print("\n" + "="*50)
            print(f"✅ [Final Answer]:\n{final_answer}")
            print("="*50)
            print("Check the logs/ folder to see the telemetry data!")
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"Error: {e}")

if __name__ == "__main__":
    main()
