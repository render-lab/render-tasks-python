from render import Retry

LLM_RETRY = Retry(max_retries=5, wait_duration_ms=2000, backoff_scaling=2)
