from render import Retry

AWAIT_DEPLOY_RETRY = Retry(max_retries=120, wait_duration_ms=15000, backoff_scaling=1)
PROVISION_RETRY = Retry(max_retries=80, wait_duration_ms=15000, backoff_scaling=1)
RENDER_RETRY = Retry(max_retries=3, wait_duration_ms=1000, backoff_scaling=2)

ORCHESTRATOR_RETRY = Retry(max_retries=0, wait_duration_ms=0, backoff_scaling=1)

RENDER_NO_RETRY = Retry(max_retries=0, wait_duration_ms=1000, backoff_scaling=1)
