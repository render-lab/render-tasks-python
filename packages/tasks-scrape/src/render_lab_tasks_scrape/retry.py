from render import Retry

SCRAPE_RETRY = Retry(max_retries=3, wait_duration_ms=1_000, backoff_scaling=2)
NO_RETRY = Retry(max_retries=0, wait_duration_ms=0, backoff_scaling=1)
