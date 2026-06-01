from dotenv import load_dotenv
import google.generativeai as genai
from openai import OpenAI
import os

load_dotenv()

provider = os.getenv("DEFAULT_PROVIDER", "gemini").lower()

if provider == "openrouter":
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        raise ValueError("Không tìm thấy OPENROUTER_API_KEY. Hãy kiểm tra file .env.")
    
    print("Đã đọc được API key OpenRouter từ .env")
    print("Key bắt đầu bằng:", api_key[:8] + "...")
    
    client = OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=api_key
    )
    
    print(f"\nDanh sách 20 model phổ biến trên OpenRouter:\n")
    models = client.models.list().data
    for i, model in enumerate(models[:20]):
        print(f"- {model.id}")
    print("\n(Và hàng trăm model khác, xem tại openrouter.ai/models)")

else:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("Không tìm thấy GEMINI_API_KEY. Hãy kiểm tra file .env.")

    print("Đã đọc được API key Gemini từ .env")
    print("Key bắt đầu bằng:", api_key[:8] + "...")

    genai.configure(api_key=api_key)

    print("\nDanh sách model hỗ trợ generateContent (Gemini):\n")

    for model in genai.list_models():
        if "generateContent" in model.supported_generation_methods:
            model_name = model.name.replace("models/", "")
            print("-", model_name)