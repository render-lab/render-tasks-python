from render import Retry

LANGSMITH_RETRY = Retry(max_retries=3, wait_duration_ms=1000, backoff_scaling=2)
LANGSMITH_REVIEW_RETRY = Retry(max_retries=20160, wait_duration_ms=30000, backoff_scaling=1)
LANGSMITH_NO_RETRY = Retry(max_retries=0, wait_duration_ms=0, backoff_scaling=1)
