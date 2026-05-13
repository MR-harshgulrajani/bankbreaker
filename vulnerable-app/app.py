"""
BankBreaker - Intentionally Vulnerable Banking Application
For educational/VAPT demonstration purposes only.

VULNERABILITIES PLANTED:
1. SQL Injection     - /login (unsanitized query)
2. XSS              - /profile (reflected input, no sanitization)
3. IDOR             - /account/<id> (no ownership check)
4. Broken Auth      - JWT with weak secret + no expiry check
5. CSRF             - /transfer (no CSRF token)
6. Privilege Escal. - /profile/update (role parameter accepted from user)
"""

from flask import Flask, jsonify, request, session
from flask_cors import CORS
import psycopg2
import psycopg2.extras
import os
import jwt
import hashlib
import time
from datetime import datetime

app = Flask(__name__)
CORS(app, supports_credentials=True)

# VULNERABILITY: Weak secret key
SECRET_KEY = os.environ.get('SECRET_KEY', 'weak_secret_123')
app.secret_key = SECRET_KEY

DB_CONFIG = {
    'host': os.environ.get('DB_HOST', 'bank-db'),
    'port': int(os.environ.get('DB_PORT', 5432)),
    'database': os.environ.get('DB_NAME', 'bankdb'),
    'user': os.environ.get('DB_USER', 'bankadmin'),
    'password': os.environ.get('DB_PASSWORD', 'bank123')
}

vuln_log = []

def get_db():
    try:
        return psycopg2.connect(**DB_CONFIG)
    except Exception as e:
        return None

def log_vuln(vuln_type, detail, endpoint):
    entry = {
        'type': vuln_type,
        'detail': detail,
        'endpoint': endpoint,
        'time': datetime.now().isoformat(),
        'ip': request.remote_addr
    }
    vuln_log.append(entry)
    print(f"[VULN] {vuln_type} at {endpoint}: {detail}")

# ── Public endpoints ──────────────────────────────────────────────────────────

@app.route('/')
def home():
    return jsonify({
        'app': 'BankBreaker - Vulnerable Banking API',
        'warning': 'INTENTIONALLY VULNERABLE - For VAPT Demo Only',
        'endpoints': {
            'POST /login':             'Login (VULN: SQL Injection)',
            'GET  /account/<id>':      'Get account (VULN: IDOR)',
            'POST /transfer':          'Transfer money (VULN: CSRF)',
            'GET  /profile/<user_id>': 'View profile (VULN: XSS)',
            'POST /profile/update':    'Update profile (VULN: Priv Escalation)',
            'GET  /admin/users':       'Admin panel (VULN: Broken Auth)',
            'GET  /health':            'Health check',
            'GET  /vuln-log':          'View triggered vulnerabilities',
        }
    })

@app.route('/health')
def health():
    conn = get_db()
    if conn:
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM users")
        users = cur.fetchone()[0]
        conn.close()
        return jsonify({'status': 'RUNNING', 'users': users,
                        'note': 'INTENTIONALLY VULNERABLE APP'})
    return jsonify({'status': 'DB_ERROR'}), 503

@app.route('/vuln-log')
def get_vuln_log():
    return jsonify({
        'total_vulnerabilities_triggered': len(vuln_log),
        'log': vuln_log
    })

# ── VULNERABILITY 1: SQL INJECTION ───────────────────────────────────────────
@app.route('/login', methods=['POST'])
def login():
    """
    VULNERABILITY: SQL Injection
    Normal login: username=john_doe&password=password123
    SQLi bypass:  username=' OR '1'='1'-- &password=anything
    SQLi bypass2: username=admin'--&password=anything
    """
    data = request.get_json() or {}
    form = request.form
    username = form.get('username') or data.get('username', '')
    password = form.get('password') or data.get('password', '')

    conn = get_db()
    if not conn:
        return jsonify({'error': 'DB error'}), 500

    cur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)

    # VULNERABLE: Direct string interpolation — SQL injection possible
    query = f"SELECT * FROM users WHERE username='{username}' AND password='{hashlib.md5(password.encode()).hexdigest()}'"

    # Detect SQLi attempt
    sqli_chars = ["'", '"', '--', ';', 'OR', 'or', '1=1', 'DROP', 'UNION']
    if any(c in username for c in sqli_chars):
        log_vuln('SQL_INJECTION', f'Payload: {username}', '/login')
        # Still execute — intentionally vulnerable
        try:
            raw_query = f"SELECT * FROM users WHERE username='{username}' AND password=md5('{password}')"
            cur.execute(raw_query)
        except Exception as e:
            # Try without md5 for bypass
            try:
                bypass_query = f"SELECT * FROM users WHERE username='{username}'"
                cur.execute(bypass_query)
            except Exception:
                conn.close()
                return jsonify({'error': 'Query failed', 'query': raw_query}), 500
    else:
        cur.execute(query)

    user = cur.fetchone()
    conn.close()

    if user:
        # VULNERABILITY: Weak JWT — short secret, no expiry
        token = jwt.encode(
            {'user_id': user['id'], 'username': user['username'], 'role': user['role']},
            SECRET_KEY, algorithm='HS256'
        )
        return jsonify({
            'message': 'Login successful',
            'token': token,
            'user': {'id': user['id'], 'username': user['username'], 'role': user['role']},
            'hint': 'JWT uses weak secret — try cracking it with hashcat or john'
        })

    return jsonify({'error': 'Invalid credentials'}), 401

# ── VULNERABILITY 2: IDOR ─────────────────────────────────────────────────────
@app.route('/account/<int:account_id>')
def get_account(account_id):
    """
    VULNERABILITY: IDOR (Insecure Direct Object Reference)
    No check that the requesting user OWNS this account.
    Try /account/1, /account/2, /account/3 etc to see any account.
    """
    token = request.headers.get('Authorization', '').replace('Bearer ', '')

    if not token:
        return jsonify({'error': 'No token provided'}), 401

    try:
        decoded = jwt.decode(token, SECRET_KEY, algorithms=['HS256'])
        requesting_user_id = decoded.get('user_id')
    except Exception:
        return jsonify({'error': 'Invalid token'}), 403

    conn = get_db()
    if not conn:
        return jsonify({'error': 'DB error'}), 500

    cur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)

    # VULNERABLE: No check that account belongs to requesting user
    cur.execute("SELECT a.*, u.username, u.full_name FROM accounts a JOIN users u ON a.user_id=u.id WHERE a.id=%s", (account_id,))
    account = cur.fetchone()
    conn.close()

    if not account:
        return jsonify({'error': 'Account not found'}), 404

    # Log IDOR if accessing another user's account
    if account['user_id'] != requesting_user_id:
        log_vuln('IDOR', f'User {requesting_user_id} accessed account of user {account["user_id"]}', f'/account/{account_id}')

    return jsonify({
        'account_id': account['id'],
        'owner': account['full_name'],
        'username': account['username'],
        'account_number': account['account_number'],
        'balance': float(account['balance']),
        'type': account['account_type'],
        'idor_note': 'No ownership check — any logged-in user can see any account'
    })

# ── VULNERABILITY 3: XSS ─────────────────────────────────────────────────────
@app.route('/profile/<int:user_id>')
def get_profile(user_id):
    """
    VULNERABILITY: Reflected XSS
    The 'note' query parameter is reflected without sanitization.
    Try: /profile/1?note=<script>alert('XSS')</script>
    """
    note = request.args.get('note', '')

    # Log XSS attempt
    if '<script>' in note.lower() or 'onerror' in note.lower() or 'onload' in note.lower():
        log_vuln('XSS', f'Payload in note param: {note}', f'/profile/{user_id}')

    conn = get_db()
    if not conn:
        return jsonify({'error': 'DB error'}), 500

    cur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
    cur.execute("SELECT id, username, email, full_name, role FROM users WHERE id=%s", (user_id,))
    user = cur.fetchone()
    conn.close()

    if not user:
        return jsonify({'error': 'User not found'}), 404

    return jsonify({
        'user': dict(user),
        # VULNERABLE: Unsanitized user input reflected back
        'note': note,
        'xss_note': 'note parameter is reflected without sanitization'
    })

# ── VULNERABILITY 4: CSRF ─────────────────────────────────────────────────────
@app.route('/transfer', methods=['POST'])
def transfer():
    """
    VULNERABILITY: CSRF — No CSRF token required
    Any page can make a cross-site request to this endpoint.
    Also: No amount validation — negative amounts possible.
    """
    token = request.headers.get('Authorization', '').replace('Bearer ', '')
    if not token:
        return jsonify({'error': 'No token'}), 401

    try:
        decoded = jwt.decode(token, SECRET_KEY, algorithms=['HS256'])
    except Exception:
        return jsonify({'error': 'Invalid token'}), 403

    data = request.get_json() or {}
    form = request.form
    to_account = form.get('to_account') or data.get('to_account', '')
    amount = float(form.get('amount') or data.get('amount', 0))
    description = form.get('description') or data.get('description', 'Transfer')

    log_vuln('CSRF', f'Transfer of {amount} to {to_account} — no CSRF token checked', '/transfer')

    conn = get_db()
    if not conn:
        return jsonify({'error': 'DB error'}), 500

    cur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)

    # Get sender account
    cur.execute("SELECT * FROM accounts WHERE user_id=%s", (decoded['user_id'],))
    from_acc = cur.fetchone()

    if not from_acc:
        conn.close()
        return jsonify({'error': 'No account found'}), 404

    # VULNERABLE: No negative amount check
    cur.execute("UPDATE accounts SET balance=balance-%s WHERE id=%s", (amount, from_acc['id']))
    cur.execute("UPDATE accounts SET balance=balance+%s WHERE account_number=%s", (amount, to_account))
    cur.execute(
        "INSERT INTO transactions (from_account,to_account,amount,description) VALUES (%s,%s,%s,%s)",
        (from_acc['account_number'], to_account, amount, description)
    )
    conn.commit()
    conn.close()

    return jsonify({
        'message': 'Transfer successful',
        'from': from_acc['account_number'],
        'to': to_account,
        'amount': amount,
        'csrf_note': 'No CSRF token was required for this transfer'
    })

# ── VULNERABILITY 5: PRIVILEGE ESCALATION ────────────────────────────────────
@app.route('/profile/update', methods=['POST'])
def update_profile():
    """
    VULNERABILITY: Privilege Escalation
    The 'role' field is accepted from user input without validation.
    Send role=admin to escalate privileges.
    """
    token = request.headers.get('Authorization', '').replace('Bearer ', '')
    if not token:
        return jsonify({'error': 'No token'}), 401

    try:
        decoded = jwt.decode(token, SECRET_KEY, algorithms=['HS256'])
    except Exception:
        return jsonify({'error': 'Invalid token'}), 403

    data = request.get_json() or {}
    email = data.get('email', '')
    role = data.get('role', 'user')  # VULNERABLE: Role accepted from user

    if role == 'admin':
        log_vuln('PRIVILEGE_ESCALATION', f'User {decoded["username"]} escalated to admin', '/profile/update')

    conn = get_db()
    if not conn:
        return jsonify({'error': 'DB error'}), 500

    cur = conn.cursor()
    # VULNERABLE: Directly updates role from user-supplied value
    cur.execute("UPDATE users SET email=%s, role=%s WHERE id=%s", (email, role, decoded['user_id']))
    conn.commit()
    conn.close()

    # Return new JWT with escalated role
    new_token = jwt.encode(
        {'user_id': decoded['user_id'], 'username': decoded['username'], 'role': role},
        SECRET_KEY, algorithm='HS256'
    )

    return jsonify({
        'message': 'Profile updated',
        'new_role': role,
        'new_token': new_token,
        'priv_esc_note': 'Role was accepted directly from user input — escalation successful'
    })

# ── VULNERABILITY 6: BROKEN AUTH ─────────────────────────────────────────────
@app.route('/admin/users')
def admin_users():
    """
    VULNERABILITY: Broken Authentication
    JWT secret is weak (weak_secret_123) — can be cracked with hashcat.
    Also: No server-side session validation — forged tokens accepted.
    Try forging: {"user_id":1,"username":"admin","role":"admin"}
    signed with secret: weak_secret_123
    """
    token = request.headers.get('Authorization', '').replace('Bearer ', '')
    if not token:
        return jsonify({'error': 'No token'}), 401

    try:
        # VULNERABLE: Weak secret — brute-forceable
        decoded = jwt.decode(token, SECRET_KEY, algorithms=['HS256'])
    except Exception as e:
        return jsonify({'error': 'Invalid token', 'detail': str(e)}), 403

    if decoded.get('role') != 'admin':
        return jsonify({'error': 'Admin only', 'your_role': decoded.get('role')}), 403

    log_vuln('BROKEN_AUTH', f'Admin panel accessed by {decoded.get("username")} — check if token was forged', '/admin/users')

    conn = get_db()
    if not conn:
        return jsonify({'error': 'DB error'}), 500

    cur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
    cur.execute("SELECT id, username, email, role, created_at FROM users ORDER BY id")
    users = cur.fetchall()
    cur.execute("SELECT * FROM admin_users")
    admins = cur.fetchall()
    conn.close()

    return jsonify({
        'all_users': [dict(u) for u in users],
        'admin_table': [dict(a) for a in admins],
        'broken_auth_note': 'JWT signed with weak secret — crack with: hashcat -a 0 -m 16500 token.txt wordlist.txt'
    })

@app.route('/transactions')
def get_transactions():
    token = request.headers.get('Authorization', '').replace('Bearer ', '')
    if not token:
        return jsonify({'error': 'No token'}), 401
    try:
        decoded = jwt.decode(token, SECRET_KEY, algorithms=['HS256'])
    except Exception:
        return jsonify({'error': 'Invalid token'}), 403

    conn = get_db()
    cur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
    cur.execute("SELECT * FROM transactions ORDER BY timestamp DESC LIMIT 20")
    txns = cur.fetchall()
    conn.close()
    return jsonify({'transactions': [dict(t) for t in txns]})

if __name__ == '__main__':
    print("""
    ╔══════════════════════════════════════════════╗
    ║  BankBreaker - Vulnerable Banking App       ║
    ║  INTENTIONALLY INSECURE - VAPT DEMO ONLY   ║
    ╚══════════════════════════════════════════════╝
    """)
    app.run(host='0.0.0.0', port=5000, debug=True)
