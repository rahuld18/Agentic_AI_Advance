import os
import json
import logging
from typing import List, Dict, Any, TypedDict, Annotated, Union
from dotenv import load_dotenv

# Load environment variables (Topic 8: Config Management)
load_dotenv()

from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode

from core.reliability import retry_with_exponential_backoff, CircuitBreaker
from core.monitor import monitor
from core.reliability import CircuitBreakerOpenException
from memory.manager import MemoryManager
from security.scanner import scanner, GuardrailViolation
from tools.toolkit import sentinel_toolkit
from vision.processor import vision_engine

logger = logging.getLogger("Sentinel.Engine")

# --- Agent State Definition (Topic 5: Typed State) ---
class AgentState(TypedDict):
    input: str
    context: str
    thoughts: List[str]
    evaluations: List[float]
    selected_thought: str
    tool_results: List[Dict]
    final_answer: str
    cost_report: Dict
    errors: List[str]

class SentinelOrchestrator:
    """
    Topic 5: Planning Algorithms - Tree-of-Thought Agent.
    Orchestrates the complex lifecycle of an agentic task.
    """
    def __init__(self, model_name: str = "gemini-3-flash-preview"):
        self.model_name = model_name
        self.llm = ChatGoogleGenerativeAI(model=model_name, temperature=0.7)
        self.memory = MemoryManager()
        self.cb = CircuitBreaker()
        
        # Build the Graph
        self.workflow = self._create_workflow()
        self.app = self.workflow.compile()

    # --- Node Implementations ---

    def analyze_node(self, state: AgentState) -> Dict:
        """Initial scan and context gathering."""
        try:
            # Topic 2: Guardrails
            clean_input = scanner.scan_input(state["input"])
            
            # Topic 4: Memory Retrieval
            long_term = self.memory.search_long_term(clean_input)
            short_term = self.memory.get_short_term_context()
            
            context = f"Short-term:\n{short_term}\n\nRelated Knowledge:\n{long_term}"
            return {"context": context, "input": clean_input}
        except GuardrailViolation as e:
            return {"errors": [str(e)], "final_answer": "Access Denied by Security Guardrails."}

    def generate_thoughts_node(self, state: AgentState) -> Dict:
        """Topic 5: Tree-of-Thought - Branching."""
        prompt = f"""
        Problem: {state['input']}
        Context: {state['context']}
        
        Generate 3 distinct reasoning paths (thoughts) to solve this.
        Format your response as a JSON list of strings.
        """
        response = self.llm.invoke(prompt)
        
        # Topic 8: Cost Tracking
        monitor.update_usage(self.model_name, 
                             response.usage_metadata.get("input_tokens", 0), 
                             response.usage_metadata.get("output_tokens", 0))
        
        # Topic 5: Robust JSON Parsing for thoughts
        try:
            content = response.content.strip()
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()
                
            thoughts = json.loads(content)
            return {"thoughts": thoughts}
        except:
            # Fallback if LLM doesn't return JSON
            return {"thoughts": [response.content]}

    def evaluate_thoughts_node(self, state: AgentState) -> Dict:
        """Topic 5: Tree-of-Thought - Evaluation Path."""
        if not state.get("thoughts"): return {"selected_thought": "Failed to plan."}
        
        scores = []
        for t in state["thoughts"]:
            val_prompt = f"Rate this plan from 0-1 for effectiveness: {t}"
            # In a real ToT, we'd use another LLM call or a heuristic. 
            # Here we simulate with a simple check.
            scores.append(0.85 if "search" in t.lower() or "sql" in t.lower() else 0.5)
            
        best_idx = scores.index(max(scores))
        return {"selected_thought": state["thoughts"][best_idx], "evaluations": scores}

    def execute_node(self, state: AgentState) -> Dict:
        """Executes the selected thought by selecting and calling tools."""
        thought = state["selected_thought"]
        logger.info(f"Executing plan: {thought}")
        
        # Topic 3: Structured Tool calling with Schema Awareness
        db_schema = "Table: inventory (id, item, stock)"
        tool_descriptions = [f"{t.name}: {t.description}" for t in sentinel_toolkit]
        
        tool_prompt = f"""
        Plan: "{thought}"
        Available Tools: {tool_descriptions}
        Database Schema: {db_schema}
        
        Identify the tool and arguments. Arguments MUST match the tool's schema.
        Note: For send_notification, you need: channel, message, and recipient.
        
        Respond with a JSON object: {{"tool": "tool_name", "args": {{...}}}}
        """
        response = self.llm.invoke(tool_prompt)
        
        try:
            content = response.content.strip()
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()
                
            call = json.loads(content)
            tool_name = call.get("tool")
            tool_args = call.get("args", {})
            
            if tool_name and tool_name != "none":
                # Topic 2: Validation
                safe, msg = scanner.validate_tool_args(tool_name, tool_args)
                if not safe: return {"final_answer": msg}
                
                selected_tool = next((t for t in sentinel_toolkit if t.name == tool_name), None)
                if selected_tool:
                    logger.info(f"Calling Tool: {tool_name} with {tool_args}")
                    result = selected_tool.invoke(tool_args)
                    return {"final_answer": result, "tool_results": [{"tool": tool_name, "result": result}]}
            
        except Exception as e:
            logger.error(f"Execution failed: {e}. Raw: {response.content}")
            
        return {"final_answer": f"Processed: {thought}"}

    def reflect_node(self, state: AgentState) -> Dict:
        """Topic 5 & 6: Reflection & Reliability."""
        final = state.get("final_answer", "")
        
        # Self-Critique
        critique_prompt = f"Review this answer for accuracy and potential hallucination: {final}"
        # ... logic to potentially loop back if reflection fails ...
        
        # Topic 4: Episodic Memory Storage
        self.memory.add_episode(state["input"], final, "Success", 1.0)
        
        return {"cost_report": monitor.get_report()}

    # --- Workflow Construction ---

    def _create_workflow(self) -> StateGraph:
        builder = StateGraph(AgentState)
        
        builder.add_node("analyze", self.analyze_node)
        builder.add_node("plan", self.generate_thoughts_node)
        builder.add_node("evaluate", self.evaluate_thoughts_node)
        builder.add_node("execute", self.execute_node)
        builder.add_node("reflect", self.reflect_node)
        
        builder.set_entry_point("analyze")
        builder.add_edge("analyze", "plan")
        builder.add_edge("plan", "evaluate")
        builder.add_edge("evaluate", "execute")
        builder.add_edge("execute", "reflect")
        builder.add_edge("reflect", END)
        
        return builder

    def run(self, user_input: str) -> str:
        """Orchestrates the full run."""
        state = {
            "input": user_input,
            "thoughts": [],
            "evaluations": [],
            "tool_results": [],
            "errors": []
        }
        
        # Topic 6: Retry Logic integration
        @retry_with_exponential_backoff(max_retries=2)
        def _execute_run():
             return self.app.invoke(state)
        
        final_state = _execute_run()
        
        # Topic 2: Output Guardrails
        safe_output = scanner.scan_output(final_state.get("final_answer", "No answer."))
        return safe_output

if __name__ == "__main__":
    engine = SentinelOrchestrator()
    print(engine.run("Who is the admin of the system?"))
