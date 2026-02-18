# Wallet Service - High-Concurrency Virtual Wallet System

A production-ready wallet service for gaming platforms built with FastAPI, PostgreSQL, and Redis. Handles millions of transactions with data integrity, concurrency control, and idempotency.

---

## 📋 Table of Contents

- [Overview](#-overview)
- [Features](#-features)
- [Tech Stack](#️-tech-stack)
- [Prerequisites](#-prerequisites)
- [Quick Start](#-quick-start)
- [Project Structure](#-project-structure)
- [API Documentation](#-api-documentation)
- [Manual Testing Commands](#-manual-testing-commands)
- [Concurrency Strategy](#-concurrency-strategy)

---

## 🎯 Overview

This wallet service manages virtual credits (Gold Coins, Diamonds, Loyalty Points) for a gaming platform. It ensures:

- **Data Integrity** — No lost transactions, no negative balances
- **Concurrency Control** — Handles thousands of simultaneous requests
- **Idempotency** — Prevents duplicate transactions
- **Audit Trail** — Complete transaction history

---

## ✨ Features

### Core Functionality

- ✅ **Top-up** — Users purchase credits (real money → virtual credits)
- ✅ **Bonus** — System issues free credits (referral bonuses, rewards)
- ✅ **Spend** — Users spend credits on in-game items
- ✅ **Balance Check** — Real-time balance queries

### Advanced Features

- 🔒 **Row-level locking** — Prevents race conditions
- 🔑 **Idempotency with Redis** — No duplicate transactions
- 📊 **Double-entry ledger** — Complete audit trail
- 🐳 **Dockerized** — One-command setup
- ⚡ **High concurrency** — Handles 1000+ requests/second

---

## 🛠️ Tech Stack

| Component   | Technology          | Purpose                        |
|-------------|---------------------|--------------------------------|
| API Layer   | FastAPI             | High-performance async framework |
| Database    | PostgreSQL 15       | ACID compliance, row-level locking |
| Cache       | Redis 7             | Idempotency storage            |
| ORM         | SQLAlchemy 2.0      | Database abstraction           |
| Container   | Docker + Compose    | Easy deployment                |

---

## 📦 Prerequisites

- Docker (20.10+)
- Docker Compose (v2.0+)
- curl (for testing)
- 4GB RAM minimum

---

## 🚀 Quick Start

### 1. Clone and Setup

```bash
git clone https://github.com/alimurtzaa/wallet-service.git
cd wallet-service
```

### 2. Start the Application

```bash
# Build and start all services
docker-compose up -d

# This starts:
# - PostgreSQL on port 5432
# - Redis on port 6379
# - FastAPI on port 8000

# Check if all services are running
docker-compose ps

# Expected output:
# Name                    Status
# wallet_api              Up
# wallet_postgres         Up (healthy)
# wallet_redis            Up (healthy)
```

### 3. Verify Installation

```bash
# Check health endpoint
curl http://localhost:8000/health

# Expected: {"status":"healthy"}
```

---

## 📁 Project Structure

```
wallet-service/
│
├── app/                          # Main application code
│   ├── __init__.py               # Makes app a Python package
│   ├── main.py                   # FastAPI app initialization
│   ├── database.py               # Database connection & session
│   ├── models.py                 # SQLAlchemy ORM models
│   ├── schemas.py                # Pydantic request/response models
│   ├── redis_client.py           # Redis connection & idempotency
│   └── routes.py                 # API endpoints
│
├── docker-compose.yml            # Multi-container setup
├── Dockerfile                    # API service container
├── requirements.txt              # Python dependencies
├── seed.sql                      # Initial data (users, assets, wallets)
└── README.md                     # This file
```

---

## 📚 API Documentation

### Base URL

```
http://localhost:8000/api/v1
```

### Initial Data (Seeded Automatically)

| User ID | Name     | Gold Coins | Diamonds  | Loyalty Points |
|---------|----------|------------|-----------|----------------|
| 1       | treasury | 1,000,000  | 1,000,000 | 1,000,000      |
| 2       | alice    | 1,000      | 500       | 2,000          |
| 3       | bob      | 500        | 1,000     | 1,500          |

---

### Endpoints

#### 1. Check Health

```http
GET /health
```

```bash
curl http://localhost:8000/health
```

**Response:**
```json
{
  "status": "healthy"
}
```

---

#### 2. Check Balance

```http
GET /api/v1/wallets/balance/{user_id}?asset_name={asset}
```

**Parameters:**

| Parameter  | Type    | Description                                      | Example     |
|------------|---------|--------------------------------------------------|-------------|
| user_id    | integer | User ID (1=treasury, 2=alice, 3=bob)             | 2           |
| asset_name | string  | Asset type: `GOLD_COINS`, `DIAMONDS`, `LOYALTY_POINTS` | GOLD_COINS |

```bash
curl "http://localhost:8000/api/v1/wallets/balance/2?asset_name=GOLD_COINS"
```

**Response:**
```json
{
  "user_id": 2,
  "user_name": "alice",
  "asset_name": "GOLD_COINS",
  "balance": 1000.0
}
```

**Status Codes:** `200` Success · `404` User or asset not found · `422` Validation error

---

#### 3. Top-up (Purchase Credits)

```http
POST /api/v1/wallets/top-up
Content-Type: application/json
```

**Request Body:**

| Field           | Type    | Description                        | Example     |
|-----------------|---------|------------------------------------|-------------|
| user_id         | integer | User ID receiving credits          | 2           |
| asset_name      | string  | Asset type                         | GOLD_COINS  |
| amount          | decimal | Amount to add (> 0)                | 500         |
| idempotency_key | string  | Unique key to prevent duplicates   | "topup-001" |

```bash
curl -X POST http://localhost:8000/api/v1/wallets/top-up \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": 2,
    "asset_name": "GOLD_COINS",
    "amount": 500,
    "idempotency_key": "topup-001"
  }'
```

**Response:**
```json
{
  "status": "success",
  "message": "Added 500 GOLD_COINS to user 2",
  "transaction_id": 1
}
```

**Status Codes:** `200` Success · `400` Insufficient treasury funds · `404` User or asset not found · `409` Duplicate transaction

---

#### 4. Bonus (Free Credits)

```http
POST /api/v1/wallets/bonus
Content-Type: application/json
```

**Request Body:**

| Field           | Type    | Description                        | Example      |
|-----------------|---------|------------------------------------|--------------|
| user_id         | integer | User ID receiving bonus            | 3            |
| asset_name      | string  | Asset type                         | DIAMONDS     |
| amount          | decimal | Amount to add (> 0)                | 300          |
| idempotency_key | string  | Unique key to prevent duplicates   | "bonus-001"  |

```bash
curl -X POST http://localhost:8000/api/v1/wallets/bonus \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": 3,
    "asset_name": "DIAMONDS",
    "amount": 300,
    "idempotency_key": "bonus-001"
  }'
```

**Response:**
```json
{
  "status": "success",
  "message": "Added 300 DIAMONDS bonus to user 3",
  "transaction_id": 2
}
```

---

#### 5. Spend (Purchase Item)

```http
POST /api/v1/wallets/spend
Content-Type: application/json
```

**Request Body:**

| Field           | Type    | Description                        | Example      |
|-----------------|---------|------------------------------------|--------------|
| user_id         | integer | User ID spending credits           | 2            |
| asset_name      | string  | Asset type                         | GOLD_COINS   |
| amount          | decimal | Amount to spend (> 0)              | 200          |
| idempotency_key | string  | Unique key to prevent duplicates   | "spend-001"  |

```bash
curl -X POST http://localhost:8000/api/v1/wallets/spend \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": 2,
    "asset_name": "GOLD_COINS",
    "amount": 200,
    "idempotency_key": "spend-001"
  }'
```

**Response:**
```json
{
  "status": "success",
  "message": "User 2 spent 200 GOLD_COINS",
  "transaction_id": 3
}
```

---

## 🧪 Manual Testing Commands

```bash
# 1. Check Alice's Gold balance
curl "http://localhost:8000/api/v1/wallets/balance/2?asset_name=GOLD_COINS"

# 2. Add 500 Gold to Alice
curl -X POST http://localhost:8000/api/v1/wallets/top-up \
  -H "Content-Type: application/json" \
  -d '{"user_id":2,"asset_name":"GOLD_COINS","amount":500,"idempotency_key":"manual-1"}'

# 3. Check balance again (should be 1500)
curl "http://localhost:8000/api/v1/wallets/balance/2?asset_name=GOLD_COINS"

# 4. Alice spends 200 Gold
curl -X POST http://localhost:8000/api/v1/wallets/spend \
  -H "Content-Type: application/json" \
  -d '{"user_id":2,"asset_name":"GOLD_COINS","amount":200,"idempotency_key":"manual-2"}'

# 5. Check balance (should be 1300)
curl "http://localhost:8000/api/v1/wallets/balance/2?asset_name=GOLD_COINS"

# 6. Give Bob 300 Diamond bonus
curl -X POST http://localhost:8000/api/v1/wallets/bonus \
  -H "Content-Type: application/json" \
  -d '{"user_id":3,"asset_name":"DIAMONDS","amount":300,"idempotency_key":"manual-3"}'

# 7. Check Bob's Diamond balance (should be 1300)
curl "http://localhost:8000/api/v1/wallets/balance/3?asset_name=DIAMONDS"

# 8. Try to spend more than balance (should fail)
curl -X POST http://localhost:8000/api/v1/wallets/spend \
  -H "Content-Type: application/json" \
  -d '{"user_id":2,"asset_name":"GOLD_COINS","amount":5000,"idempotency_key":"manual-4"}'
```

### Database Verification

```bash
# View all transactions
docker exec -it wallet_postgres psql -U postgres -d wallet -c "SELECT * FROM transactions;"

# View all wallets with balances
docker exec -it wallet_postgres psql -U postgres -d wallet -c "
SELECT u.name, a.name, w.balance 
FROM wallets w
JOIN users u ON w.user_id = u.id
JOIN assets a ON w.asset_id = a.id
ORDER BY u.name, a.name;"

# Check Redis idempotency keys
docker exec -it wallet_redis redis-cli KEYS "idem:*"
```

### Expected Test Results

After running all tests, you should see:

**Final Balances:**

| User     | Gold Coins | Diamonds  | Loyalty Points |
|----------|------------|-----------|----------------|
| Treasury | 999,700    | 999,700   | 1,000,000      |
| Alice    | 1,300      | 500       | 2,000          |
| Bob      | 500        | 1,300     | 1,500          |

**Transactions Table:**

```
id | idempotency_key | user_id | amount |  type  
----+-----------------+---------+--------+--------
 1 | test1           |       2 | 500.00 | TOP_UP
 2 | bonus1          |       3 | 300.00 | BONUS
 3 | spend1          |       2 | 200.00 | SPEND
```

---

## 🔒 Concurrency Strategy

### How We Handle 1000+ Requests/Second

**Row-Level Locking**

```sql
SELECT * FROM wallets WHERE id = 123 FOR UPDATE;
```

Locks only the specific wallet being updated. Other users' wallets remain accessible, preventing race conditions.

**Consistent Lock Order**

Always locks the treasury wallet first, then the user wallet. This prevents deadlocks between concurrent transactions.

**Idempotency with Redis**

```python
# Same request with same key = same response
exists = await redis.get(f"idem:{key}")
if exists:
    return json.loads(exists)
```

24-hour TTL on keys prevents duplicate transactions from retries.

**Version Field (Optimistic Locking)**

Each wallet has a version number. Updates fail on version mismatch, prompting the client to retry with fresh data.

### Concurrent Scenario Example

When 100 users try to spend the last 100 credits simultaneously:

1. The first transaction locks the wallet
2. All others wait for the lock to release
3. After the first completes, the balance is 0
4. The remaining 99 transactions fail with `"Insufficient balance"`

**No negative balances ever occur.**

---

## 👤 Author

**Murtza Ali**

[GitHub](https://github.com/alimurtzaa/)

> Feel free to reach out or contribute via GitHub!
