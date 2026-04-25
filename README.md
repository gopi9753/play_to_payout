# Playto Payout Engine

## Setup

```bash
docker-compose up --build
# In another terminal:
docker-compose exec web python seed.py
```

## Run Tests

```bash
docker-compose exec web python manage.py test
```

## API

- `GET /api/v1/dashboard/` - Merchant dashboard
- `POST /api/v1/payouts/` - Request payout (with `Idempotency-Key` header)

## Celery

Celery worker runs automatically. To process payouts, trigger the `process_payouts` task.

## Deployment

Deploy to [Railway](https://railway.app/) or [Render](https://render.com/) using Docker.