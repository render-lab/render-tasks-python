from render import Retry

STRAPI_NO_RETRY = Retry(max_retries=0, wait_duration_ms=0, backoff_scaling=1)
STRAPI_RETRY = Retry(max_retries=3, wait_duration_ms=1_000, backoff_scaling=2)
