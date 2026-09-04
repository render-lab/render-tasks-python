from render import Retry

NO_RETRY = Retry(max_retries=0, wait_duration_ms=0, backoff_scaling=1)
