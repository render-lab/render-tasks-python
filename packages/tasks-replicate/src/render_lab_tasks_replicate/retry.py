from render import Retry

REPLICATE_AWAIT_PREDICTION_RETRY = Retry(max_retries=720, wait_duration_ms=5000, backoff_scaling=1)
REPLICATE_AWAIT_TRAINING_RETRY = Retry(max_retries=2880, wait_duration_ms=30000, backoff_scaling=1)
REPLICATE_READ_RETRY = Retry(max_retries=3, wait_duration_ms=1000, backoff_scaling=2)
REPLICATE_NO_RETRY = Retry(max_retries=0, wait_duration_ms=0, backoff_scaling=1)
