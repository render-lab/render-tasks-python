from render import Retry

POSTHOG_EXPORT_RETRY = Retry(max_retries=480, wait_duration_ms=15000, backoff_scaling=1)
POSTHOG_QUERY_RETRY = Retry(max_retries=360, wait_duration_ms=5000, backoff_scaling=1)
POSTHOG_NO_RETRY = Retry(max_retries=0, wait_duration_ms=1000, backoff_scaling=1)
POSTHOG_RETRY = Retry(max_retries=3, wait_duration_ms=1000, backoff_scaling=2)
