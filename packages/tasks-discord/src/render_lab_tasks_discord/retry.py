from render import Retry

DISCORD_RETRY = Retry(max_retries=3, wait_duration_ms=1000, backoff_scaling=2)
AWAIT_BUTTON_RETRY = Retry(max_retries=360, wait_duration_ms=10000, backoff_scaling=1)
AWAIT_REACTION_RETRY = Retry(max_retries=360, wait_duration_ms=10000, backoff_scaling=1)
