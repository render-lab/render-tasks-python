# Stripe tasks for Python

Install `render-lab-tasks-stripe`. Import wrapped tasks and raw `*_impl` functions
from `render_lab_tasks_stripe.tasks`, and register its `app` with your workflow.
Pass `Deps(stripe=...)` to raw implementations for hermetic tests.

## Environment

`STRIPE_API_KEY` is read lazily for REST operations. `STRIPE_WEBHOOK_SECRET` is
used by `verify_webhook` when `secret` is omitted. Verification needs no API key.
Requests make one attempt; durable task retries own retry policy.

The pack covers invoices, dunning, refunds, customers, subscriptions, payment
intents, Checkout sessions, and webhook HMAC verification. Dunning reads then
attempts payment once; its result uses the post-attempt invoice. Signature
verification checks a 300-second age tolerance and accepts rotated v1 signatures.
No live payment or refund has been performed for this port.
