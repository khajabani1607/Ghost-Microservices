# Ghost — a dead man's switch for microservices

Ghost watches a fleet of microservices via heartbeats. When a heartbeat stops arriving, a Redis
key silently expires — that expiry *is* the alert. Ghost then walks a dependency graph in
Postgres to compute which downstream services are about to be affected (the "blast radius"),
not just which one died. A Kafka consumer separately tracks rolling p95 latency per service and
raises drift alerts before a service goes fully dark.

Three demo business services (orders, payment, inventory) generate real traffic: they run their
own databases and APIs, and choreograph a **strictly sequential** order-fulfilment saga over
RabbitMQ — inventory is never touched until payment has actually cleared:

```
order.created  ──▶  payment-service charges the card
                     │
      ┌──────────────┴──────────────┐
      ▼ payment.processed           ▼ payment.failed
orders-service marks the order      orders-service cancels the order
"payment_confirmed" and publishes   (inventory is never touched)
order.payment_confirmed
      │
      ▼
inventory-service reserves stock
      │
      ┌──────────────┴──────────────────┐
      ▼ inventory.reserved              ▼ inventory.out_of_stock
orders-service marks the order          orders-service cancels the order and
"confirmed"                             publishes payment.refund_requested —
                                         payment-service refunds the already-
                                         captured payment (compensating action)
```

Every step re-publishes `order.updated` so the dashboard's per-order progress stepper
(Placed → Payment → Inventory → Confirmed) updates live. You can watch the same messages land
on the `domain_events` exchange in the RabbitMQ management UI.

## Architecture

```
                         ┌─────────────┐
                         │   Vue UI    │  d3 dependency graph, live CRUD panels,
                         │  (frontend) │  chaos button — all over one WebSocket
                         └──────┬──────┘
                                │ ws + REST (via nginx)
                    ┌───────────┴────────────┐
                    │        ghost-api        │  FastAPI ingestion + registry +
                    │  (registers services,   │  blast-radius graph + WS relay
                    │  ingests heartbeats,    │
                    │  relays domain events)  │
                    └───┬───────┬─────────┬───┘
                        │       │         │
                  Postgres    Redis     Kafka  (heartbeats, latency-alerts, incidents)
                (registry,  (heartbeat            │
                 incidents,  TTL keys —      ghost-consumer (rolling p95)
                 partitioned  expiry = alert)      │
                 heartbeat_log)              ghost-redis-watcher
                                              (subscribes to key-expiry,
                                               walks dependency graph,
                                               writes Incident + blast radius)

        RabbitMQ "domain_events" topic exchange (order.*, payment.*, inventory.*)
                    │              │                  │
             orders-service  payment-service   inventory-service
             (own MongoDB)   (own Postgres)     (own Postgres)
```

Every business service also POSTs a heartbeat to `ghost-api` on an interval — that's the only
coupling between the business domain and the monitoring platform.

## Services

| Service              | Role                                              | Host port |
|-----------------------|---------------------------------------------------|------|
| `ghost-api`           | Ingestion API, service registry, dependency graph, WebSocket relay, chaos button | 8010 |
| `ghost-consumer`       | Kafka consumer — rolling p95 latency per service   | – |
| `ghost-redis-watcher`  | Detects expired heartbeat keys, computes blast radius, writes incidents | – |
| `orders-service`       | Order CRUD + saga orchestration (MongoDB)          | 8001 |
| `payment-service`      | Payment CRUD, reacts to `order.created`            | 8002 |
| `inventory-service`    | Inventory CRUD, reacts to `order.created`          | 8003 |
| `frontend`             | Vue 3 + d3 dashboard                               | 8080 |
| `postgres`             | one instance, one database per service (ghost, payments, inventory) | 5433 |
| `mongo`                | orders-service's document store                    | 27018 |
| `redis`                | heartbeat TTL keys                                 | 6380 |
| `kafka`                | heartbeat/latency/incident event streams           | 9095 |
| `rabbitmq`             | domain event choreography + management UI          | 5673 / 15673 |

Host ports are shifted off their defaults (5433 instead of 5432, 6380 instead of 6379, etc.) so the
stack doesn't collide with other Postgres/Redis/Kafka containers you might already have running.
Everything still talks to everything else over the internal Docker network on the standard ports —
this only affects what you'd hit from your host machine.

## Why orders live in MongoDB

Persistence is chosen per service (polyglot persistence):

- **orders → MongoDB.** An order is naturally one document: its line items are nested inside it,
  and every saga step appends to its `status_history` array, so a single read returns the
  order's full timeline (`order.created` → `payment.processed` → `inventory.reserved` …).
  Each saga step is one atomic `find_one_and_update` that `$set`s the new state and `$push`es the
  history entry together, so state and timeline can never disagree. Order ids stay integers
  (from an atomic counter document) because they travel in RabbitMQ events and payment-service
  stores them in an integer column.
- **payments, inventory → PostgreSQL.** Money and stock counts want strict relational
  guarantees and a fixed schema.

## Running it

```bash
cp .env.example .env
docker compose up --build
```

Then open http://localhost:8080. Give services ~15s to register and start heartbeating.

Hit the **Chaos** button on the dashboard — it stops a random demo service's container via the
Docker socket, Ghost's dependency graph immediately flags the blast radius in red, and the
service auto-restarts after `CHAOS_RECOVERY_SECONDS` (default 20s) so you can watch recovery too.

RabbitMQ management UI: http://localhost:15673 (user/pass in `.env`) — watch the `domain_events`
exchange for live order/payment/inventory choreography. Ghost's own API docs: http://localhost:8010/docs.

## Notes on the chaos button

`ghost-api` mounts the Docker socket (`/var/run/docker.sock`) to start/stop sibling containers.
This works out of the box with Docker Desktop (Windows/Mac, WSL2 backend) and native Linux Docker.
