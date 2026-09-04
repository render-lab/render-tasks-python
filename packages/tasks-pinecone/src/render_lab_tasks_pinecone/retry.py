from render import Retry

PINECONE_IMPORT_RETRY = Retry(max_retries=2880, wait_duration_ms=30000, backoff_scaling=1)
PINECONE_RETRY = Retry(max_retries=3, wait_duration_ms=1000, backoff_scaling=2)
PINECONE_PROVISION_RETRY = Retry(max_retries=80, wait_duration_ms=15000, backoff_scaling=1)
PINECONE_NO_RETRY = Retry(max_retries=0, wait_duration_ms=0, backoff_scaling=1)
