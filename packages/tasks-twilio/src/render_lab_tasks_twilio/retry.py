from render import Retry

TWILIO_AWAIT_RETRY = Retry(max_retries=180, wait_duration_ms=10000, backoff_scaling=1)
TWILIO_NO_RETRY = Retry(max_retries=0, wait_duration_ms=1000, backoff_scaling=1)
TWILIO_READ_RETRY = Retry(max_retries=3, wait_duration_ms=1000, backoff_scaling=2)
