"""
Agent v2 – Improved ReAct Agent with:
  • Telemetry integration (PerformanceTracker)
  • Retry on parse errors (up to 2 retries per step)
  • Conversation history for multi-turn context
  • Better system prompt with few-shot examples
"""
import os
import re
import json
import time
from typing import List, Dict, Any, Optional
from src.core.llm_provider import LLMProvider
from src.telemetry.logger import logger
from src.telemetry.metrics import tracker


class ReActAgentV2:
    """
    Improved ReAct Agent (v2) with retry logic, telemetry, and enhanced prompts.
    """

    def __init__(self, llm: LLMProvider, tools: List[Dict[str, Any]], max_steps: int = 7):
        self.llm = llm
        self.tools = tools
        self.max_steps = max_steps
        self.history: List[Dict[str, str]] = []
        self.total_tokens = 0
        self.total_cost = 0.0

    # ------------------------------------------------------------------ #
    #  System prompt – v2: includes few-shot example + stricter rules
    # ------------------------------------------------------------------ #
    def get_system_prompt(self) -> str:
        tool_descriptions = "\n".join(
            [f"- {t['name']}: {t['description']}" for t in self.tools]
        )
        return f"""You are a professional Travel Planning Assistant.
You solve the user's request step by step using the tools below.

## Available Tools
{tool_descriptions}

## Response Format (STRICT)
At each step you MUST output exactly ONE Thought and ONE Action.

Thought: <your reasoning for this step>
Action:
```json
{{
    "tool": "<tool_name>",
    "args": {{<arguments as JSON>}}
}}
```

After the system provides an Observation, continue with the next Thought.

When you have collected ALL necessary information, output:
Thought: I have gathered all information and can now give the final answer.
Final Answer: <your comprehensive answer to the user, in Vietnamese>

## Rules
1. Output ONLY ONE Thought + ONE Action per step.
2. The Action MUST be valid JSON inside ```json``` fences.
3. Do NOT invent tools that are not listed above.
4. Do NOT write the Observation yourself — it is provided by the system.
5. Always respond in Vietnamese in your Final Answer.
6. If a tool returns an error, try a different approach or argument.

## Example
User: Tìm chuyến bay từ Hà Nội đến Đà Nẵng ngày 2024-01-15
Thought: I need to search for flights from Hanoi (HAN) to Da Nang (DAD) using their IATA codes.
Action:
```json
{{
    "tool": "search_flights",
    "args": {{"origin": "HAN", "destination": "DAD", "date": "2024-01-15"}}
}}
```
Observation: {{"flights": [{{"airline": "Vietjet Air", "price_vnd": 1200000}}]}}
Thought: I have found the flights. I can give the final answer now.
Final Answer: Chuyến bay rẻ nhất từ Hà Nội đến Đà Nẵng ngày 15/01/2024 là Vietjet Air với giá 1.200.000 VNĐ.
"""

    # ------------------------------------------------------------------ #
    #  Main loop
    # ------------------------------------------------------------------ #
    def run(self, user_input: str) -> str:
        logger.log_event("AGENT_V2_START", {
            "input": user_input,
            "model": self.llm.model_name,
        })
        start_time = time.time()

        current_prompt = f"User Request: {user_input}\n"
        steps = 0
        parse_retries = 0
        max_parse_retries = 2

        while steps < self.max_steps:
            logger.log_event("AGENT_V2_STEP", {"step": steps + 1})

            # 1. Call LLM
            raw_result = self.llm.generate(
                current_prompt,
                system_prompt=self.get_system_prompt(),
            )

            # Extract content & track metrics
            if isinstance(raw_result, dict):
                result = raw_result.get("content", "")
                usage = raw_result.get("usage", {})
                latency = raw_result.get("latency_ms", 0)
                tracker.track_request(
                    provider=raw_result.get("provider", "unknown"),
                    model=self.llm.model_name,
                    usage=usage,
                    latency_ms=latency,
                )
                self.total_tokens += usage.get("total_tokens", 0)
            else:
                result = str(raw_result)
                usage = {}
                latency = 0

            print(f"\n--- Step {steps + 1} ---")
            print(result)

            # 2. Check for Final Answer
            if "Final Answer:" in result:
                final_answer = result.split("Final Answer:", 1)[1].strip()
                elapsed = int((time.time() - start_time) * 1000)
                logger.log_event("AGENT_V2_END", {
                    "steps": steps + 1,
                    "status": "success",
                    "total_tokens": self.total_tokens,
                    "total_latency_ms": elapsed,
                })
                return final_answer

            # 3. Parse Action JSON
            action_match = re.search(
                r'```json\s*(\{.*?\})\s*```', result, re.DOTALL
            )

            if not action_match:
                parse_retries += 1
                logger.log_event("LLM_METRIC", {
                    "error": "JSON Parser Error",
                    "retry": parse_retries,
                })
                if parse_retries > max_parse_retries:
                    observation = (
                        "SYSTEM ERROR: Could not parse Action after multiple retries. "
                        "Please output Final Answer with whatever information you have."
                    )
                else:
                    observation = (
                        "Error: Could not parse Action. Remember to wrap your JSON "
                        "in ```json ... ``` tags. Try again."
                    )
                current_prompt += f"\n{result}\nObservation: {observation}\n"
                steps += 1
                continue

            # Reset retry counter on successful parse
            parse_retries = 0

            try:
                action_data = json.loads(action_match.group(1))
                tool_name = action_data.get("tool")
                tool_args = action_data.get("args", {})

                observation = self._execute_tool(tool_name, tool_args)
                logger.log_event("TOOL_EXECUTION", {
                    "tool": tool_name,
                    "args": tool_args,
                    "result_preview": observation[:300],
                })

            except json.JSONDecodeError as e:
                logger.log_event("LLM_METRIC", {"error": "Invalid JSON", "details": str(e)})
                observation = f"Error: Invalid JSON. Details: {e}"
            except Exception as e:
                logger.log_event("LLM_METRIC", {"error": "Execution Error", "details": str(e)})
                observation = f"Error executing tool: {e}"

            print(f"Observation: {observation}")
            current_prompt += f"\n{result}\nObservation: {observation}\n"
            steps += 1

        elapsed = int((time.time() - start_time) * 1000)
        logger.log_event("AGENT_V2_END", {
            "steps": steps,
            "status": "timeout",
            "total_tokens": self.total_tokens,
            "total_latency_ms": elapsed,
        })
        return "Xin lỗi, tôi không thể hoàn thành yêu cầu trong số bước cho phép."

    # ------------------------------------------------------------------ #
    #  Streaming loop (Server-Sent Events)
    # ------------------------------------------------------------------ #
    def run_stream(self, user_input: str):
        """Generator that yields each step of the thought process."""
        logger.log_event("AGENT_V2_STREAM_START", {"input": user_input})
        start_time = time.time()
        current_prompt = f"User Request: {user_input}\n"
        steps = 0
        parse_retries = 0
        max_parse_retries = 2

        while steps < self.max_steps:
            raw_result = self.llm.generate(
                current_prompt,
                system_prompt=self.get_system_prompt(),
            )
            
            result = raw_result.get("content", "") if isinstance(raw_result, dict) else str(raw_result)
            
            # Extract thought and action parts for UI display
            thought_text = "Thinking..."
            if "Thought:" in result:
                parts = result.split("Thought:")
                if len(parts) > 1:
                    thought_text = parts[1].split("Action:")[0].split("Final Answer:")[0].strip()
                    
            yield {"type": "thought", "content": thought_text, "raw": result}

            if "Final Answer:" in result:
                final_answer = result.split("Final Answer:", 1)[1].strip()
                yield {"type": "final_answer", "content": final_answer}
                return

            action_match = re.search(r'```json\s*(\{.*?\})\s*```', result, re.DOTALL)
            if not action_match:
                parse_retries += 1
                if parse_retries > max_parse_retries:
                    observation = "SYSTEM ERROR: Could not parse Action after multiple retries. Please output Final Answer."
                else:
                    observation = "Error: Could not parse Action. Wrap JSON in ```json ... ``` tags."
                current_prompt += f"\n{result}\nObservation: {observation}\n"
                yield {"type": "observation", "content": observation}
                steps += 1
                continue

            parse_retries = 0
            try:
                action_data = json.loads(action_match.group(1))
                tool_name = action_data.get("tool")
                tool_args = action_data.get("args", {})
                yield {"type": "action", "tool": tool_name, "args": tool_args}
                
                observation = self._execute_tool(tool_name, tool_args)
                yield {"type": "observation", "content": observation}
            except Exception as e:
                observation = f"Error executing tool: {e}"
                yield {"type": "observation", "content": observation}

            current_prompt += f"\n{result}\nObservation: {observation}\n"
            steps += 1

        yield {"type": "final_answer", "content": "Xin lỗi, tôi không thể hoàn thành yêu cầu trong số bước cho phép."}

    # ------------------------------------------------------------------ #
    #  Tool execution
    # ------------------------------------------------------------------ #
    def _execute_tool(self, tool_name: str, args: dict) -> str:
        for tool in self.tools:
            if tool["name"] == tool_name:
                try:
                    func = tool["function"]
                    return func(**args)
                except TypeError as e:
                    return f"Error: Wrong arguments for {tool_name}. {e}"
                except Exception as e:
                    return f"Error: {e}"
        return f"Error: Tool '{tool_name}' not found. Available: {[t['name'] for t in self.tools]}"
