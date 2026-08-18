"""
CampusFind - Lost & Found Portal
Full-Stack Backend: Flask + SQLite
"""

from flask import Flask, request, jsonify, send_from_directory
import sqlite3, hashlib, jwt, datetime, os, functools

app = Flask(__name__, static_folder='static', template_folder='templates')
app.config['SECRET_KEY'] = 'campusfind-secret-2024'
DB_PATH = 'campusfind.db'

# ─────────────────────────────────────────
# DATABASE SETUP
# ─────────────────────────────────────────
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()

    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        role TEXT DEFAULT 'student',
        department TEXT,
        created_at TEXT DEFAULT (datetime('now'))
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        category TEXT NOT NULL,
        description TEXT,
        location TEXT NOT NULL,
        status TEXT DEFAULT 'lost',
        reported_by INTEGER,
        contact TEXT,
        emoji TEXT DEFAULT '📦',
        created_at TEXT DEFAULT (datetime('now')),
        FOREIGN KEY(reported_by) REFERENCES users(id)
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS claims (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        item_id INTEGER NOT NULL,
        claimed_by INTEGER NOT NULL,
        message TEXT,
        status TEXT DEFAULT 'pending',
        created_at TEXT DEFAULT (datetime('now')),
        FOREIGN KEY(item_id) REFERENCES items(id),
        FOREIGN KEY(claimed_by) REFERENCES users(id)
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS alerts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        title TEXT NOT NULL,
        body TEXT NOT NULL,
        type TEXT DEFAULT 'info',
        read INTEGER DEFAULT 0,
        created_at TEXT DEFAULT (datetime('now')),
        FOREIGN KEY(user_id) REFERENCES users(id)
    )''')

    # Seed admin user
    pw = hashlib.sha256('admin123'.encode()).hexdigest()
    c.execute("INSERT OR IGNORE INTO users(name,email,password,role,department) VALUES(?,?,?,?,?)",
              ('Admin User','admin@campus.edu', pw, 'admin', 'Administration'))
    # Seed student user
    pw2 = hashlib.sha256('student123'.encode()).hexdigest()
    c.execute("INSERT OR IGNORE INTO users(name,email,password,role,department) VALUES(?,?,?,?,?)",
              ('Riya Kapoor','riya@campus.edu', pw2, 'student', 'Computer Science'))

    # Seed sample items
    sample = [
        ('Blue Backpack','Bag','Large blue Nike backpack with laptop pocket','Library, 2nd Floor','found','🎒','arjun@campus.edu'),
        ('Key Ring (3 keys)','Accessories','Silver key ring with 3 keys and Pikachu charm','Canteen Block B','lost','🔑','priya@campus.edu'),
        ('MacBook Charger','Electronics','Apple 65W USB-C charger, white','CS Lab 204','found','💻','lab@campus.edu'),
        ('Student ID Card','ID','Student ID for Roll No. 2021CS045','Admin Building','claimed','🪪','admin@campus.edu'),
        ('Sony WH Headphones','Electronics','Sony WH-1000XM4, black with scratch on left cup','Gym Entrance','lost','🎧','riya@campus.edu'),
        ('iPhone (Black Case)','Electronics','iPhone 14, black case with cracked screen protector','Auditorium','found','📱','security@campus.edu'),
        ('Water Bottle','Accessories','Green Decathlon bottle, 750ml','Sports Ground','found','🍶','sports@campus.edu'),
        ('Brown Wallet','Accessories','Brown leather wallet, contains cash and cards','Cafeteria','lost','👛','amit@campus.edu'),
        ('Casio Calculator','Electronics','Casio fx-991EX scientific calculator','Exam Hall 3','found','🧮','examcell@campus.edu'),
        ('Blue Umbrella','Other','Foldable blue umbrella with black handle','Bus Stop','found','☂️','transport@campus.edu'),
    ]
    for s in sample:
        c.execute("INSERT OR IGNORE INTO items(name,category,description,location,status,emoji,contact,reported_by) VALUES(?,?,?,?,?,?,?,1)", s)

    # Seed alerts for student (id=2)
    alerts = [
        (2,'Match Found!','Your lost headphones may match an item found at the Gym today.','success'),
        (2,'Item Verified','Your report for blue backpack has been verified by admin.','info'),
        (2,'Expiry Reminder','3 items expiring soon — unclaimed items donated after 30 days.','warning'),
        (2,'New Item Nearby','An iPhone was found at the Auditorium, 80m from your location.','info'),
    ]
    for a in alerts:
        c.execute("INSERT OR IGNORE INTO alerts(user_id,title,body,type) VALUES(?,?,?,?)", a)

    conn.commit()
    conn.close()
    print("✅ Database initialized.")

# ─────────────────────────────────────────
# AUTH HELPERS
# ─────────────────────────────────────────
def token_required(f):
    @functools.wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        if not token:
            return jsonify({'error': 'Token missing'}), 401
        try:
            data = jwt.decode(token, app.config['SECRET_KEY'], algorithms=['HS256'])
            request.user = data
        except jwt.ExpiredSignatureError:
            return jsonify({'error': 'Token expired'}), 401
        except Exception:
            return jsonify({'error': 'Invalid token'}), 401
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @functools.wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        try:
            data = jwt.decode(token, app.config['SECRET_KEY'], algorithms=['HS256'])
            if data.get('role') != 'admin':
                return jsonify({'error': 'Admin only'}), 403
            request.user = data
        except Exception:
            return jsonify({'error': 'Unauthorized'}), 401
        return f(*args, **kwargs)
    return decorated

# ─────────────────────────────────────────
# SERVE FRONTEND
# ─────────────────────────────────────────
@app.route('/')
def index():
    return send_from_directory('templates', 'index.html')

@app.route('/static/<path:path>')
def serve_static(path):
    return send_from_directory('static', path)

# ─────────────────────────────────────────
# AUTH ROUTES
# ─────────────────────────────────────────
@app.route('/api/register', methods=['POST'])
def register():
    d = request.json
    if not d or not d.get('email') or not d.get('password') or not d.get('name'):
        return jsonify({'error': 'Name, email and password required'}), 400
    pw = hashlib.sha256(d['password'].encode()).hexdigest()
    try:
        conn = get_db()
        conn.execute("INSERT INTO users(name,email,password,department) VALUES(?,?,?,?)",
                     (d['name'], d['email'], pw, d.get('department','')))
        conn.commit()
        conn.close()
        return jsonify({'message': 'Registered successfully'}), 201
    except sqlite3.IntegrityError:
        return jsonify({'error': 'Email already registered'}), 409

@app.route('/api/login', methods=['POST'])
def login():
    d = request.json
    if not d:
        return jsonify({'error': 'No data'}), 400
    pw = hashlib.sha256(d.get('password','').encode()).hexdigest()
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE email=? AND password=?", (d.get('email'), pw)).fetchone()
    conn.close()
    if not user:
        return jsonify({'error': 'Invalid email or password'}), 401
    token = jwt.encode({
        'id': user['id'], 'name': user['name'],
        'email': user['email'], 'role': user['role'],
        'exp': datetime.datetime.utcnow() + datetime.timedelta(hours=24)
    }, app.config['SECRET_KEY'], algorithm='HS256')
    return jsonify({'token': token, 'user': {'id': user['id'], 'name': user['name'], 'email': user['email'], 'role': user['role'], 'department': user['department']}})

@app.route('/api/me', methods=['GET'])
@token_required
def me():
    conn = get_db()
    user = conn.execute("SELECT id,name,email,role,department,created_at FROM users WHERE id=?", (request.user['id'],)).fetchone()
    conn.close()
    return jsonify(dict(user))

# ─────────────────────────────────────────
# ITEMS ROUTES
# ─────────────────────────────────────────
@app.route('/api/items', methods=['GET'])
def get_items():
    conn = get_db()
    status = request.args.get('status')
    category = request.args.get('category')
    q = request.args.get('q','').strip()
    sql = "SELECT i.*, u.name as reporter_name FROM items i LEFT JOIN users u ON i.reported_by=u.id WHERE 1=1"
    params = []
    if status and status != 'all': sql += " AND i.status=?"; params.append(status)
    if category and category != 'all': sql += " AND i.category=?"; params.append(category)
    if q: sql += " AND (i.name LIKE ? OR i.location LIKE ? OR i.description LIKE ?)"; params += [f'%{q}%']*3
    sql += " ORDER BY i.created_at DESC"
    items = [dict(r) for r in conn.execute(sql, params).fetchall()]
    conn.close()
    return jsonify(items)

@app.route('/api/items/<int:item_id>', methods=['GET'])
def get_item(item_id):
    conn = get_db()
    item = conn.execute("SELECT i.*, u.name as reporter_name FROM items i LEFT JOIN users u ON i.reported_by=u.id WHERE i.id=?", (item_id,)).fetchone()
    conn.close()
    if not item: return jsonify({'error': 'Not found'}), 404
    return jsonify(dict(item))

@app.route('/api/items', methods=['POST'])
@token_required
def create_item():
    d = request.json
    if not d or not d.get('name') or not d.get('location'):
        return jsonify({'error': 'Name and location required'}), 400
    emoji_map = {'Electronics':'📱','Accessories':'🔑','Bag':'🎒','ID':'🪪','Other':'📦'}
    emoji = emoji_map.get(d.get('category','Other'), '📦')
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO items(name,category,description,location,status,emoji,contact,reported_by) VALUES(?,?,?,?,?,?,?,?)",
        (d['name'], d.get('category','Other'), d.get('description',''),
         d['location'], d.get('status','lost'), emoji,
         d.get('contact', request.user['email']), request.user['id'])
    )
    item_id = cur.lastrowid
    # Create alert for all users about new item
    if d.get('status') == 'found':
        conn.execute("INSERT INTO alerts(user_id,title,body,type) SELECT id,?,?,? FROM users WHERE id!=?",
                     (f"New Found Item: {d['name']}", f"A {d['name']} was found at {d['location']}.", 'info', request.user['id']))
    conn.commit()
    item = dict(conn.execute("SELECT * FROM items WHERE id=?", (item_id,)).fetchone())
    conn.close()
    return jsonify(item), 201

@app.route('/api/items/<int:item_id>', methods=['PUT'])
@token_required
def update_item(item_id):
    d = request.json
    conn = get_db()
    item = conn.execute("SELECT * FROM items WHERE id=?", (item_id,)).fetchone()
    if not item: conn.close(); return jsonify({'error': 'Not found'}), 404
    if item['reported_by'] != request.user['id'] and request.user.get('role') != 'admin':
        conn.close(); return jsonify({'error': 'Forbidden'}), 403
    fields = {k: d[k] for k in ('name','category','description','location','status','contact') if k in d}
    if fields:
        set_clause = ', '.join(f"{k}=?" for k in fields)
        conn.execute(f"UPDATE items SET {set_clause} WHERE id=?", list(fields.values()) + [item_id])
        conn.commit()
    updated = dict(conn.execute("SELECT * FROM items WHERE id=?", (item_id,)).fetchone())
    conn.close()
    return jsonify(updated)

@app.route('/api/items/<int:item_id>', methods=['DELETE'])
@token_required
def delete_item(item_id):
    conn = get_db()
    item = conn.execute("SELECT * FROM items WHERE id=?", (item_id,)).fetchone()
    if not item: conn.close(); return jsonify({'error': 'Not found'}), 404
    if item['reported_by'] != request.user['id'] and request.user.get('role') != 'admin':
        conn.close(); return jsonify({'error': 'Forbidden'}), 403
    conn.execute("DELETE FROM items WHERE id=?", (item_id,))
    conn.commit(); conn.close()
    return jsonify({'message': 'Deleted'})

@app.route('/api/my-items', methods=['GET'])
@token_required
def my_items():
    conn = get_db()
    items = [dict(r) for r in conn.execute("SELECT * FROM items WHERE reported_by=? ORDER BY created_at DESC", (request.user['id'],)).fetchall()]
    conn.close()
    return jsonify(items)

# ─────────────────────────────────────────
# CLAIMS ROUTES
# ─────────────────────────────────────────
@app.route('/api/claims', methods=['POST'])
@token_required
def create_claim():
    d = request.json
    if not d or not d.get('item_id'):
        return jsonify({'error': 'item_id required'}), 400
    conn = get_db()
    item = conn.execute("SELECT * FROM items WHERE id=?", (d['item_id'],)).fetchone()
    if not item: conn.close(); return jsonify({'error': 'Item not found'}), 404
    existing = conn.execute("SELECT id FROM claims WHERE item_id=? AND claimed_by=?", (d['item_id'], request.user['id'])).fetchone()
    if existing: conn.close(); return jsonify({'error': 'Already claimed'}), 409
    conn.execute("INSERT INTO claims(item_id,claimed_by,message) VALUES(?,?,?)",
                 (d['item_id'], request.user['id'], d.get('message','')))
    # Notify item reporter
    conn.execute("INSERT INTO alerts(user_id,title,body,type) VALUES(?,?,?,?)",
                 (item['reported_by'], f"Claim Request: {item['name']}",
                  f"{request.user['name']} has submitted a claim for your item '{item['name']}'.", 'info'))
    conn.commit(); conn.close()
    return jsonify({'message': 'Claim submitted successfully'}), 201

@app.route('/api/claims/<int:item_id>', methods=['GET'])
@token_required
def get_claims(item_id):
    conn = get_db()
    claims = [dict(r) for r in conn.execute(
        "SELECT c.*, u.name as claimer_name, u.email as claimer_email FROM claims c JOIN users u ON c.claimed_by=u.id WHERE c.item_id=?",
        (item_id,)).fetchall()]
    conn.close()
    return jsonify(claims)

# ─────────────────────────────────────────
# ALERTS ROUTES
# ─────────────────────────────────────────
@app.route('/api/alerts', methods=['GET'])
@token_required
def get_alerts():
    conn = get_db()
    alerts = [dict(r) for r in conn.execute(
        "SELECT * FROM alerts WHERE user_id=? ORDER BY created_at DESC", (request.user['id'],)).fetchall()]
    conn.close()
    return jsonify(alerts)

@app.route('/api/alerts/<int:alert_id>/read', methods=['PUT'])
@token_required
def mark_read(alert_id):
    conn = get_db()
    conn.execute("UPDATE alerts SET read=1 WHERE id=? AND user_id=?", (alert_id, request.user['id']))
    conn.commit(); conn.close()
    return jsonify({'message': 'Marked as read'})

@app.route('/api/alerts/read-all', methods=['PUT'])
@token_required
def mark_all_read():
    conn = get_db()
    conn.execute("UPDATE alerts SET read=1 WHERE user_id=?", (request.user['id'],))
    conn.commit(); conn.close()
    return jsonify({'message': 'All alerts marked as read'})

# ─────────────────────────────────────────
# STATS ROUTE
# ─────────────────────────────────────────
@app.route('/api/stats', methods=['GET'])
def get_stats():
    conn = get_db()
    total = conn.execute("SELECT COUNT(*) FROM items").fetchone()[0]
    lost = conn.execute("SELECT COUNT(*) FROM items WHERE status='lost'").fetchone()[0]
    found = conn.execute("SELECT COUNT(*) FROM items WHERE status='found'").fetchone()[0]
    claimed = conn.execute("SELECT COUNT(*) FROM items WHERE status='claimed'").fetchone()[0]
    users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    conn.close()
    return jsonify({'total': total, 'lost': lost, 'found': found, 'claimed': claimed, 'users': users})

# ─────────────────────────────────────────
# ADMIN ROUTES
# ─────────────────────────────────────────
@app.route('/api/admin/items', methods=['GET'])
@admin_required
def admin_get_items():
    conn = get_db()
    items = [dict(r) for r in conn.execute(
        "SELECT i.*, u.name as reporter_name, u.email as reporter_email FROM items i LEFT JOIN users u ON i.reported_by=u.id ORDER BY i.created_at DESC"
    ).fetchall()]
    conn.close()
    return jsonify(items)

@app.route('/api/admin/items/<int:item_id>/status', methods=['PUT'])
@admin_required
def admin_update_status(item_id):
    d = request.json
    status = d.get('status')
    if status not in ('lost','found','claimed'):
        return jsonify({'error': 'Invalid status'}), 400
    conn = get_db()
    item = conn.execute("SELECT * FROM items WHERE id=?", (item_id,)).fetchone()
    if not item: conn.close(); return jsonify({'error': 'Not found'}), 404
    conn.execute("UPDATE items SET status=? WHERE id=?", (status, item_id))
    # Notify reporter
    conn.execute("INSERT INTO alerts(user_id,title,body,type) VALUES(?,?,?,?)",
                 (item['reported_by'], f"Item Status Updated",
                  f"Your item '{item['name']}' has been marked as {status} by admin.", 'info'))
    conn.commit()
    updated = dict(conn.execute("SELECT * FROM items WHERE id=?", (item_id,)).fetchone())
    conn.close()
    return jsonify(updated)

@app.route('/api/admin/users', methods=['GET'])
@admin_required
def admin_users():
    conn = get_db()
    users = [dict(r) for r in conn.execute("SELECT id,name,email,role,department,created_at FROM users ORDER BY created_at DESC").fetchall()]
    conn.close()
    return jsonify(users)

# ─────────────────────────────────────────
# RUN
# ─────────────────────────────────────────
if __name__ == '__main__':
    init_db()
    print("\n🚀 CampusFind running at: http://localhost:5000\n")
    app.run(debug=True, port=5000)
