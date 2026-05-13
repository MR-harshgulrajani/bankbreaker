-- BankBreaker - Vulnerable Banking Database

CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,
    email VARCHAR(100),
    full_name VARCHAR(100),
    role VARCHAR(20) DEFAULT 'user',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE accounts (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    account_number VARCHAR(20) UNIQUE NOT NULL,
    balance DECIMAL(15,2) DEFAULT 0.00,
    account_type VARCHAR(20) DEFAULT 'savings',
    status VARCHAR(20) DEFAULT 'active'
);

CREATE TABLE transactions (
    id SERIAL PRIMARY KEY,
    from_account VARCHAR(20),
    to_account VARCHAR(20),
    amount DECIMAL(15,2),
    description VARCHAR(200),
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE admin_users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50),
    password VARCHAR(255),
    access_level VARCHAR(20) DEFAULT 'full'
);

-- Weak MD5 passwords (vulnerability: no bcrypt)
INSERT INTO users (username, password, email, full_name, role) VALUES
('john_doe',    md5('password123'),  'john@bank.com',    'John Doe',    'user'),
('jane_smith',  md5('jane2024'),     'jane@bank.com',    'Jane Smith',  'user'),
('bob_wilson',  md5('bob1234'),      'bob@bank.com',     'Bob Wilson',  'user'),
('alice_jones', md5('alice999'),     'alice@bank.com',   'Alice Jones', 'user'),
('admin',       md5('admin123'),     'admin@bank.com',   'Bank Admin',  'admin');

INSERT INTO accounts (user_id, account_number, balance, account_type) VALUES
(1, 'ACC-001-JOHN',  50000.00,  'savings'),
(2, 'ACC-002-JANE',  125000.00, 'savings'),
(3, 'ACC-003-BOB',   8500.00,   'checking'),
(4, 'ACC-004-ALICE', 250000.00, 'savings'),
(5, 'ACC-005-ADMIN', 999999.00, 'admin');

INSERT INTO transactions (from_account, to_account, amount, description) VALUES
('ACC-001-JOHN',  'ACC-002-JANE',  1000.00, 'Rent payment'),
('ACC-002-JANE',  'ACC-003-BOB',   500.00,  'Loan repayment'),
('ACC-004-ALICE', 'ACC-001-JOHN',  2500.00, 'Business transfer'),
('ACC-003-BOB',   'ACC-004-ALICE', 100.00,  'Gift');

-- Admin table with plaintext password (vulnerability)
INSERT INTO admin_users (username, password, access_level) VALUES
('superadmin', 'superpass123', 'full');
