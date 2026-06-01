import os
import sys
import json
from flask import Flask, request, jsonify, render_template, Response, stream_with_context
from flask_cors import CORS
from dotenv import load_dotenv

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.core.gemini_provider import GeminiProvider
from src.core.openai_provider import OpenAIProvider
from src.core.openrouter_provider import OpenRouterProvider
from src.agent.chatbot import Chatbot
from src.agent.agent_v2 import ReActAgentV2
from src.tools.travel import get_travel_tools

load_dotenv()

app = Flask(__name__)
CORS(app)

def get_llm():
    provider_name = os.getenv("DEFAULT_PROVIDER", "gemini").lower()
    if provider_name == "openai":
        return OpenAIProvider()
    elif provider_name == "openrouter":
        return OpenRouterProvider()
    else:
        return GeminiProvider()

# Khởi tạo sẵn LLM và Agent để chạy nhanh hơn
llm = get_llm()
tools = get_travel_tools()
chatbot = Chatbot(llm)
agent = ReActAgentV2(llm=llm, tools=tools, max_steps=7)

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.json
    if not data or "query" not in data:
        return jsonify({"error": "No query provided"}), 400
        
    query = data["query"]
    mode = data.get("mode", "agent") # 'chatbot' or 'agent'
    
    try:
        if mode == "chatbot":
            answer = chatbot.chat(query)
            return jsonify({
                "status": "success", 
                "answer": answer,
                "mode": "chatbot"
            })
        else:
            agent.total_tokens = 0
            answer = agent.run(query)
            return jsonify({
                "status": "success", 
                "answer": answer,
                "mode": "agent",
                "tokens": agent.total_tokens
            })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/stream_chat", methods=["GET"])
def stream_chat():
    query = request.args.get("query")
    mode = request.args.get("mode", "agent")
    
    if not query:
        return jsonify({"error": "No query provided"}), 400

    def generate():
        try:
            if mode == "chatbot":
                # Chatbot không có các bước thought/action, chỉ trả về final answer
                answer = chatbot.chat(query)
                yield f"data: {json.dumps({'type': 'final_answer', 'content': answer})}\n\n"
            else:
                agent.total_tokens = 0
                for event in agent.run_stream(query):
                    yield f"data: {json.dumps(event)}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'content': str(e)})}\n\n"

    return Response(stream_with_context(generate()), mimetype="text/event-stream")

if __name__ == "__main__":
    print("🚀 Starting Web Interface for Travel AI Agent...")
    print("👉 Open your browser at http://127.0.0.1:5000")
    app.run(host="127.0.0.1", port=5000, debug=True)
