import os
import re
import json
from typing import List, Dict, Any, Optional
from src.core.llm_provider import LLMProvider
from src.telemetry.logger import logger

class ReActAgent:
    """
    A ReAct-style Agent that follows the Thought-Action-Observation loop.
    """
    
    def __init__(self, llm: LLMProvider, tools: List[Dict[str, Any]], max_steps: int = 5):
        self.llm = llm
        self.tools = tools
        self.max_steps = max_steps
        self.history = []

    def get_system_prompt(self) -> str:
        """
        System prompt that instructs the agent to follow ReAct and use tools.
        """
        tool_descriptions = "\n".join([f"- {t['name']}: {t['description']}" for t in self.tools])
        return f"""
You are an intelligent Travel Assistant. You have access to the following tools:
{tool_descriptions}

You must strictly follow the Thought-Action-Observation loop. 
Format your responses exactly like this:

Thought: Consider what to do next to solve the user's request.
Action: Output a SINGLE valid JSON object representing the tool call. It must have 'tool' and 'args' keys.
Example of Action:
```json
{{
    "tool": "search_flights",
    "args": {{"origin": "Hanoi", "destination": "Da Nang", "date": "2023-10-15"}}
}}
```
Observation: <The system will provide the result of the tool here. Do not write this yourself.>

When you have the final answer to the user's request, you must use this format:
Thought: I have enough information to answer.
Final Answer: <Your detailed final response to the user>

Rules:
1. ONLY output ONE Thought and ONE Action per step.
2. The Action MUST be a valid JSON block enclosed in ```json ... ```.
3. If you don't need a tool, just output Final Answer directly.
"""

    def run(self, user_input: str) -> str:
        """
        The ReAct loop logic.
        """
        logger.log_event("AGENT_START", {"input": user_input, "model": self.llm.model_name})
        
        current_prompt = f"User Request: {user_input}\n"
        steps = 0

        while steps < self.max_steps:
            logger.log_event("AGENT_STEP", {"step": steps + 1})
            
            # 1. Generate LLM response
            result = self.llm.generate(current_prompt, system_prompt=self.get_system_prompt())
            if isinstance(result, dict):
                result = result.get("content", "")
            # Print the LLM's raw response to console so we can see its reasoning process
            print(f"\n--- Step {steps + 1} ---")
            print(result)
            
            # 2. Parse Action and execute Tool
            # Check for Final Answer
            if "Final Answer:" in result:
                final_answer = result.split("Final Answer:", 1)[1].strip()
                logger.log_event("AGENT_END", {"steps": steps + 1, "status": "success"})
                return final_answer
                
            # Parse Thought and Action
            thought_match = re.search(r'Thought:(.*?)(?:Action:|$)', result, re.DOTALL)
            thought = thought_match.group(1).strip() if thought_match else ""
            
            # Find JSON block for Action
            action_match = re.search(r'```json\s*(\{.*?\})\s*```', result, re.DOTALL)
            
            if not action_match:
                # Handle format error
                logger.log_event("LLM_METRIC", {"error": "JSON Parser Error", "raw_output": result})
                observation = "Error: Could not parse Action. Please make sure to output a valid JSON object wrapped in ```json ... ``` tags."
                current_prompt += f"\n{result}\nObservation: {observation}\n"
                steps += 1
                continue
                
            try:
                action_data = json.loads(action_match.group(1))
                tool_name = action_data.get("tool")
                tool_args = action_data.get("args", {})
                
                # 3. Call tool
                observation = self._execute_tool(tool_name, tool_args)
                logger.log_event("TOOL_EXECUTION", {"tool": tool_name, "args": tool_args, "result": observation})
                
            except json.JSONDecodeError as e:
                logger.log_event("LLM_METRIC", {"error": "Invalid JSON", "raw_output": result})
                observation = f"Error: Invalid JSON provided in Action. Details: {str(e)}"
            except Exception as e:
                logger.log_event("LLM_METRIC", {"error": "Execution Error", "details": str(e)})
                observation = f"Error executing tool: {str(e)}"
                
            # Append Observation to prompt
            print(f"Observation: {observation}")
            current_prompt += f"\n{result}\nObservation: {observation}\n"
            
            steps += 1
            
        logger.log_event("AGENT_END", {"steps": steps, "status": "timeout"})
        return "I apologize, but I could not fulfill the request within the maximum number of steps."

    def _execute_tool(self, tool_name: str, args: dict) -> str:
        """
        Helper method to execute tools by name.
        """
        for tool in self.tools:
            if tool['name'] == tool_name:
                try:
                    # Dynamically call the function with args
                    func = tool['function']
                    return func(**args)
                except TypeError as e:
                    return f"Error: Incorrect arguments provided for {tool_name}. Details: {str(e)}"
                except Exception as e:
                    return f"Error: {str(e)}"
                    
        return f"Error: Tool '{tool_name}' not found. (Hallucination Error)"
