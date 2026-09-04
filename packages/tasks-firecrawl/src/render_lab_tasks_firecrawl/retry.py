from render import Retry

FIRECRAWL_AWAIT_RETRY = Retry(max_retries=360, wait_duration_ms=10000, backoff_scaling=1)
FIRECRAWL_CANCEL_RETRY = Retry(max_retries=3, wait_duration_ms=1000, backoff_scaling=2)
FIRECRAWL_RETRY = Retry(max_retries=3, wait_duration_ms=1000, backoff_scaling=2)
FIRECRAWL_TRIGGER_RETRY = Retry(max_retries=0, wait_duration_ms=0, backoff_scaling=1)
