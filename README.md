# 🏦 BankBreaker — Vulnerable Banking App

> Intentionally vulnerable banking app for VAPT demonstration. 6 planted vulnerabilities following OWASP Top 10.

## ⚠️ WARNING
Intentionally insecure — educational use only.

## 🎯 Vulnerabilities

| # | Type | CVSS | Endpoint |
|---|---|---|---|
| 1 | SQL Injection | 9.8 CRITICAL | POST /login |
| 2 | IDOR | 8.1 HIGH | GET /account/<id> |
| 3 | XSS | 7.4 HIGH | GET /profile/<id> |
| 4 | CSRF | 8.0 HIGH | POST /transfer |
| 5 | Privilege Escalation | 8.8 HIGH | POST /profile/update |
| 6 | Broken Auth | 9.1 CRITICAL | GET /admin/users |

## 🚀 Quick Start
```bash
git clone https://github.com/MR-harshgulrajani/bankbreaker.git
cd bankbreaker
bash setup.sh
```

## 🔥 Run Attacks
```bash
bash scripts/attack.sh
```

## 🌐 URLs
- Dashboard: http://localhost:8080
- API: http://localhost:5000

## 🛠️ Stack
Docker · Flask · PostgreSQL · Nginx

## 🔗 Related
[Zero-Trust-Cage](https://github.com/MR-harshgulrajani/zero-trust-cage) — Defense side
