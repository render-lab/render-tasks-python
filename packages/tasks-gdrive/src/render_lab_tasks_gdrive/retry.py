from render import Retry

GDRIVE_RETRY = Retry(max_retries=3, wait_duration_ms=1_000, backoff_scaling=2)
