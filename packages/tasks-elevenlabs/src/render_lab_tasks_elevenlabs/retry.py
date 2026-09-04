from render import Retry

ELEVENLABS_AWAIT_DUBBING_RETRY = Retry(max_retries=360, wait_duration_ms=10000, backoff_scaling=1)
ELEVENLABS_NO_RETRY = Retry(max_retries=0, wait_duration_ms=0, backoff_scaling=1)
ELEVENLABS_READ_RETRY = Retry(max_retries=3, wait_duration_ms=1000, backoff_scaling=2)
