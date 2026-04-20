"""
THE SENTINEL: ADVANCED AI AGENT ARCHITECTURE
=============================================
This is the main entry point for the Sentinel Agent. 
It demonstrates the integration of all 8 advanced topics requested:
1. Evaluation Framework (Benchmark Suite)
2. Guardrails & Security (Input/Output Scanners)
3. Custom Tools (SQL, API, Notifications)
4. Memory Systems (Hybrid: Short, Long, Episodic)
5. Planning Algorithms (Tree-of-Thought in LangGraph)
6. Failure Handling (Circuit Breakers & Retries)
7. Multi-Modal (Gemini Vision Integration)
8. Cost Optimization (Token Monitoring & Routing)

Author: Antigravity AI
"""

import os
import sys
import logging
import json
import warnings
from dotenv import load_dotenv

# Suppress noisy warnings for a premium CLI experience (Topic 6: Reliability)
warnings.filterwarnings("ignore", category=FutureWarning)
warnings.filterwarnings("ignore", message=".*urllib3.*")

# Import our custom modules
from core.engine import SentinelOrchestrator
from core.monitor import monitor
from tools.toolkit import init_mock_db
from eval.benchmark import SentinelEvaluator

# Load environment variables (GOOGLE_API_KEY)
load_dotenv()

# Setup Logging
logging.basicConfig(
    level=logging.ERROR, # High level to keep CLI clean
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("Sentinel.Main")

def print_banner():
    """Displays a premium CLI banner."""
    banner = r"""
     _____ _            ____             _   _            _ 
    |_   _| |__   ___  / ___|  ___ _ __ | |_(_)_ __   ___| |
      | | | '_ \ / _ \ \___ \ / _ \ '_ \| __| | '_ \ / _ \ |
      | | | | | |  __/  ___) |  __/ | | | |_| | | | |  __/ |
      |_| |_| |_|\___| |____/ \___|_| |_|\__|_|_| |_|\___|_| (v1.0)
    """
    print("\033[94m" + banner + "\033[0m")
    print("\033[92m[SYSTEM] 'The Sentinel' initialized. All systems go.\033[0m")
    print("-" * 65)

def main():
    # 1. Initialization
    if not os.getenv("GOOGLE_API_KEY"):
        print("\033[91m[ERROR] GOOGLE_API_KEY not found in .env file.\033[0m")
        return

    # Initialize technical debts/mocks
    init_mock_db() # Topic 3: SQL Data Setup
    
    # 2. Setup Orchestrator (The Brain)
    # Topic 5: Planning Engine & Topic 6: Reliability
    agent = SentinelOrchestrator()
    
    print_banner()

    # 3. Interactive CLI Loop
    print("\033[93mWelcome, Commander. Enter a task or 'benchmark' to run the evaluation suite.\033[0m")
    print("(Type 'exit' to quit)\n")

    while True:
        try:
            user_input = input("\033[96mSentinel > \033[0m").strip()
            
            if user_input.lower() in ["exit", "quit"]:
                print("\033[92m[SYSTEM] Shutting down. Generating final cost report...\033[0m")
                # Topic 8: Final Cost Report
                print(json.dumps(monitor.get_report(), indent=2))
                break

            if user_input.lower() == "benchmark":
                # Topic 1: Evaluation Framework
                evaluator = SentinelEvaluator()
                report_path = evaluator.run_benchmark()
                print(f"\033[95m[EVAL] Benchmark complete. View details in: {report_path}\033[0m")
                continue

            if not user_input:
                continue

            # Topic 2: Input Guardrails & Topic 5: Execution
            # The .run() call handles the full Tree-of-Thought pipeline
            response = agent.run(user_input)
            
            print(f"\n\033[92mAgent Response:\033[0m\n{response}\n")
            print("-" * 65)

        except KeyboardInterrupt:
            print("\nForce exiting...")
            break
        except Exception as e:
            print(f"\033[91m[SYSTEM ERROR] {str(e)}\033[0m")

if __name__ == "__main__":
    main()
