# API and integrations

API access is available on the Professional and Enterprise plans.

## API keys
Admins create API keys in **Settings → Integrations → API keys**. A key is shown only once – store it securely. Revoked keys stop working immediately.

## Rate limits
The REST API allows **100 requests per minute** per API key. Requests above the limit return HTTP **429 Too Many Requests** with a `Retry-After` header. Use batching or wait before retrying.

## Webhooks
Webhooks send an HTTP POST to your URL when a work order is created, updated or closed. Failed deliveries are retried 5 times with increasing delays. Webhook logs are visible in **Settings → Integrations → Webhooks**.

## HTTP 401 Unauthorized
The API key is missing, wrong or revoked. Send it in the header `Authorization: Bearer <key>`.
