from render import Retry

EXA_READ_RETRY = Retry(max_retries=3, wait_duration_ms=1000, backoff_scaling=2)
EXA_AWAIT_RETRY = Retry(max_retries=360, wait_duration_ms=10000, backoff_scaling=1)
EXA_CANCEL_RETRY = Retry(max_retries=3, wait_duration_ms=1000, backoff_scaling=2)
EXA_IDEMPOTENT_WRITE_RETRY = Retry(max_retries=3, wait_duration_ms=1000, backoff_scaling=2)
EXA_CREATE_RETRY = Retry(max_retries=0, wait_duration_ms=0, backoff_scaling=1)
