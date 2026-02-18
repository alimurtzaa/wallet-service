DROP TABLE IF EXISTS transactions;
DROP TABLE IF EXISTS wallets;
DROP TABLE IF EXISTS users;
DROP TABLE IF EXISTS assets;

CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) UNIQUE NOT NULL,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE assets (
    id SERIAL PRIMARY KEY,
    name VARCHAR(50) UNIQUE NOT NULL
);

CREATE TABLE wallets (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    asset_id INTEGER REFERENCES assets(id),
    balance DECIMAL(10,2) DEFAULT 0 CHECK (balance >= 0),
    version INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(user_id, asset_id)
);

CREATE TABLE transactions (
    id SERIAL PRIMARY KEY,
    idempotency_key VARCHAR(100) UNIQUE NOT NULL,
    user_id INTEGER REFERENCES users(id),
    asset_id INTEGER REFERENCES assets(id),
    amount DECIMAL(10,2) NOT NULL,
    type VARCHAR(20) NOT NULL CHECK (type IN ('TOP_UP', 'BONUS', 'SPEND')),
    status VARCHAR(20) DEFAULT 'COMPLETED',
    created_at TIMESTAMP DEFAULT NOW()
);

INSERT INTO assets (name) VALUES 
    ('GOLD_COINS'),
    ('DIAMONDS'),
    ('LOYALTY_POINTS');

INSERT INTO users (name) VALUES 
    ('treasury'),
    ('alice'),
    ('bob');

INSERT INTO wallets (user_id, asset_id, balance) 
SELECT u.id, a.id, 1000000 
FROM users u, assets a 
WHERE u.name = 'treasury';

INSERT INTO wallets (user_id, asset_id, balance) 
SELECT u.id, a.id, 
    CASE a.name 
        WHEN 'GOLD_COINS' THEN 1000
        WHEN 'DIAMONDS' THEN 500
        WHEN 'LOYALTY_POINTS' THEN 2000
    END
FROM users u, assets a 
WHERE u.name = 'alice';

INSERT INTO wallets (user_id, asset_id, balance) 
SELECT u.id, a.id, 
    CASE a.name 
        WHEN 'GOLD_COINS' THEN 500
        WHEN 'DIAMONDS' THEN 1000
        WHEN 'LOYALTY_POINTS' THEN 1500
    END
FROM users u, assets a 
WHERE u.name = 'bob';
