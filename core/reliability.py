import time
import random
import logging
from typing import Callable, Any, TypeVar, Optional
from functools import wraps

# Setup basic logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("Sentinel.Reliability")

# Generic Type for return values
T = TypeVar("T")

class CircuitBreakerOpenException(Exception):
    """Raised when the circuit breaker is open and refusing requests."""
    pass

class CircuitBreaker:
    """
    Topic 6: Failure Handling & Reliability - Circuit Breaker Pattern.
    
    Prevents the system from repeatedly trying an operation that is likely to fail.
    It 'opens' after a certain number of failures and 'closes' after a cooling period.
    """
    def __init__(self, failure_threshold: int = 3, recovery_timeout: int = 30):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.failures = 0
        self.last_failure_time: Optional[float] = None
        self.state = "CLOSED" # CLOSED, OPEN, HALF_OPEN

    def record_failure(self):
        self.failures += 1
        self.last_failure_time = time.time()
        if self.failures >= self.failure_threshold:
            self.state = "OPEN"
            logger.warning(f"Circuit Breaker OPENED due to {self.failures} consecutive failures.")

    def record_success(self):
        self.failures = 0
        self.state = "CLOSED"
        self.last_failure_time = None

    def can_execute(self) -> bool:
        if self.state == "OPEN":
            if time.time() - (self.last_failure_time or 0) > self.recovery_timeout:
                self.state = "HALF_OPEN"
                logger.info("Circuit Breaker HALF_OPEN: Testing one request.")
                return True
            return False
        return True

def retry_with_exponential_backoff(
    max_retries: int = 3,
    initial_delay: float = 1.0,
    exponential_base: float = 2.0,
    jitter: bool = True
):
    """
    Topic 6: Failure Handling & Reliability - Exponential Backoff Pattern.
    
    A decorator that retries a function with increasing wait times.
    Useful for handling transient errors like API rate limits.
    """
    def decorator(func: Callable[..., T]):
        @wraps(func)
        def wrapper(*args, **kwargs) -> T:
            retries = 0
            delay = initial_delay
            
            while retries <= max_retries:
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    retries += 1
                    if retries > max_retries:
                        logger.error(f"Max retries reached. Final error: {e}")
                        raise e
                    
                    # Calculate wait time with optional jitter
                    wait_time = delay * (exponential_base ** (retries - 1))
                    if jitter:
                        wait_time += random.uniform(0, 0.1 * wait_time)
                    
                    logger.warning(f"Attempt {retries} failed: {e}. Retrying in {wait_time:.2f}s...")
                    time.sleep(wait_time)
            return func(*args, **kwargs) # Should not be reachable
        return wrapper
    return decorator

# Example Usage (Mocking an LLM call)
if __name__ == "__main__":
    cb = CircuitBreaker(failure_threshold=2, recovery_timeout=5)
    
    @retry_with_exponential_backoff(max_retries=2)
    def call_gemini_api(prompt: str):
        if not cb.can_execute():
            raise CircuitBreakerOpenException("Circuit is OPEN")
        
        # Simulate a transient failure
        if random.random() < 0.7:
            cb.record_failure()
            raise Exception("Service Unavailable (503)")
        
        cb.record_success()
        return f"Gemini says: Hello for {prompt}"

    # Simulation loop
    for i in range(5):
        try:
            print(f"--- Request {i+1} ---")
            print(call_gemini_api("Testing Reliability"))
        except Exception as e:
            print(f"Caught error: {e}")
        time.sleep(1)
