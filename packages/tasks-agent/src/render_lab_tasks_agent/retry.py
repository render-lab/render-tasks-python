from render import Retry

AGENT_RETRY = Retry(max_retries=2, wait_duration_ms=1000, backoff_scaling=2)

LOOP_RETRY = Retry(max_retries=0, wait_duration_ms=0, backoff_scaling=1)
