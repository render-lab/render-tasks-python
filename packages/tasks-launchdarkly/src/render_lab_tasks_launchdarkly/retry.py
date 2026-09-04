from render import Retry

LAUNCHDARKLY_RETRY = Retry(max_retries=3, wait_duration_ms=1000, backoff_scaling=2)
LAUNCHDARKLY_NO_RETRY = Retry(max_retries=0, wait_duration_ms=1000, backoff_scaling=1)
LAUNCHDARKLY_APPROVAL_RETRY = Retry(max_retries=5760, wait_duration_ms=15000, backoff_scaling=1)
