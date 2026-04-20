import time
import json
import logging
from typing import List, Dict
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

from core.engine import SentinelOrchestrator
from core.monitor import monitor

logger = logging.getLogger("Sentinel.Benchmark")

class SentinelEvaluator:
    """
    Topic 1: Evaluation Framework - Measure Accuracy, Latency, Cost, and Hallucination.
    """
    def __init__(self):
        self.orchestrator = SentinelOrchestrator()
        self.test_cases = [
            {
                "id": "T1",
                "task": "Query the inventory for items with stock less than 10.",
                "expected_intent": "sql_query",
                "expected_contains": "iPhone 15"
            },
            {
                "id": "T2",
                "task": "Send a Slack message to 'Ops Team' saying 'Test Alert'.",
                "expected_intent": "send_notification",
                "expected_contains": "Successfully sent Slack message"
            },
             {
                "id": "T3",
                "task": "Summarize the system's role based on long-term memory.",
                "expected_intent": "knowledge_retrieval",
                "expected_contains": "Sentinel"
            }
        ]

    def run_benchmark(self) -> str:
        results = []
        total_start = time.time()
        
        print(f"\n{'='*50}")
        print(f"🚀 STARTING SENTINEL BENCHMARK")
        print(f"{'='*50}\n")
        
        for case in self.test_cases:
            case_id = case["id"]
            task = case["task"]
            
            print(f"Running Case {case_id}: {task}")
            
            start_time = time.time()
            try:
                # Run the Agent
                response = self.orchestrator.run(task)
                latency = time.time() - start_time
                
                # Simple Hallucination Check (Deterministic in this example, LLM-based in real world)
                # Topic 1: Hallucination score
                accuracy_score = 1.0 if case["expected_contains"] in response else 0.0
                hallucination_score = 1.0 - accuracy_score
                
                results.append({
                    "id": case_id,
                    "task": task,
                    "response": response,
                    "latency": f"{latency:.2f}s",
                    "accuracy": accuracy_score,
                    "hallucination": hallucination_score,
                    "cost": monitor.get_total_cost()
                })
                
                print(f"✅ Completed. Accuracy: {accuracy_score}, Latency: {latency:.2f}s\n")
            except Exception as e:
                print(f"❌ Failed Case {case_id}: {e}\n")
                results.append({"id": case_id, "error": str(e)})

        total_duration = time.time() - total_start
        report = {
            "summary": {
                "total_cases": len(self.test_cases),
                "total_duration": f"{total_duration:.2f}s",
                "average_accuracy": sum(r.get("accuracy", 0) for r in results) / len(self.test_cases),
                "total_cost": monitor.get_total_cost()
            },
            "detailed_results": results
        }
        
        # Topic 1: Regression testing (Saves the report with versioning)
        report_path = f"eval/report_v{int(time.time())}.json"
        with open(report_path, "w") as f:
            json.dump(report, f, indent=4)
            
        print(f"{'='*50}")
        print(f"🏁 BENCHMARK COMPLETE. Report saved to {report_path}")
        print(f"Final Accuracy Score: {report['summary']['average_accuracy'] * 100}%")
        print(f"{'='*50}\n")
        
        return report_path

if __name__ == "__main__":
    from tools.toolkit import init_mock_db
    init_mock_db() # Ensure data exists
    evaluator = SentinelEvaluator()
    evaluator.run_benchmark()
