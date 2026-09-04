from render import Retry

STRIPE_RETRY = Retry(max_retries=3, wait_duration_ms=2000, backoff_scaling=2)
