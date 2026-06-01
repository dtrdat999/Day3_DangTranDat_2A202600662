"""
Chatbot Baseline - A simple LLM chatbot WITHOUT tools or ReAct reasoning.
This serves as the control group to compare against the ReAct Agent.
"""
import json
from typing import Optional
from src.core.llm_provider import LLMProvider
from src.telemetry.logger import logger


class Chatbot:
    """
    A simple chatbot that directly forwards the user's question to the LLM.
    No tools, no reasoning loop, no action parsing.
    """

    def __init__(self, llm: LLMProvider):
        self.llm = llm

    def get_system_prompt(self) -> str:
        return (
            "You are a helpful travel assistant. "
            "Answer the user's travel questions to the best of your knowledge. "
            "If you don't know something, say so honestly. "
            "Always respond in Vietnamese."
        )

    def chat(self, user_input: str) -> str:
        """
        Single-turn chat: send the prompt to the LLM and return the raw text.
        """
        logger.log_event("CHATBOT_START", {
            "input": user_input,
            "model": self.llm.model_name,
        })

        result = self.llm.generate(user_input, system_prompt=self.get_system_prompt())

        if isinstance(result, dict):
            content = result.get("content", "")
            usage = result.get("usage", {})
            latency = result.get("latency_ms", 0)
        else:
            content = str(result)
            usage = {}
            latency = 0

        logger.log_event("CHATBOT_END", {
            "output_preview": content[:200],
            "usage": usage,
            "latency_ms": latency,
        })

        return content
