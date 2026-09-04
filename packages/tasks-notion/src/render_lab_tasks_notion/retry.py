from render import Retry

NOTION_RETRY = Retry(max_retries=4, wait_duration_ms=1000, backoff_scaling=2)
NOTION_NO_RETRY = Retry(max_retries=0, wait_duration_ms=1000, backoff_scaling=1)
