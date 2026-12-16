# Stripe tasks for Python

<!-- verification:start -->
> **Experimental · Unit tested · Python**
> No live checks recorded for these 12 operations. Unit tests use simulated dependencies.
> Pin an exact version. [See results](https://render-tasks-website.onrender.com/tasks/stripe/#verification)

**Before running these operations**

- `stripe.retryCharge`, `stripe.dunningStep`, `stripe.createPaymentIntent`, `stripe.createCheckoutSession` — These operations can initiate a payment or retry a charge. Use Stripe test mode and test customers. Check the payment status before retrying.
- `stripe.refund`, `stripe.cancelSubscription` — Refunds move money and cancellation can end customer access. Check the account, amount and target ID in Stripe test mode first.
- `stripe.createInvoice` — With autoAdvance enabled, Stripe can finalize an invoice and attempt collection. Use a test customer in Stripe test mode and set autoAdvance to false.
- `stripe.createCustomer` — Use Stripe test mode and synthetic contact details. Check for an existing customer before retrying.
<!-- verification:end -->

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

## Webhook adapter

`render_lab_tasks_stripe.webhooks.stripe_adapter(on_event, ...)` returns a
registration-free adapter for `render_lab_triggers`. The callback receives the
verified event and returns `{"task": "namespace.task", "args": [event]}` or `None`.
The signing credential `STRIPE_WEBHOOK_SECRET` is read inside verification unless
provided explicitly. Importing this module does not register tasks. Signature
checks use the raw body; live delivery remains in the testing backlog.

## Installation

```sh
pip install render-lab-tasks-stripe
```
