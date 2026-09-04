from render import Retry

CLOUDINARY_SAFE_RETRY = Retry(max_retries=3, wait_duration_ms=1000, backoff_scaling=2)
CLOUDINARY_NO_RETRY = Retry(max_retries=0, wait_duration_ms=0, backoff_scaling=1)
