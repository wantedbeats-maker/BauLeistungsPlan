from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import sqlite3
import bcrypt
import json
import os
from datetime import datetime, timedelta
import uuid

app = Flask(__name__, static_folder='public', static_url_path='')
CORS(app)

DB = 'baulieistungsplan.db'

def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id TEXT PRIMARY KEY,
        phone TEXT UNIQUE,
        email TEXT UNIQUE,
        pin_hash TEXT,
        role TEXT,
        name TEXT,
        age INTEGER,
        gender TEXT,
        work TEXT,
        hobbies TEXT,
        profile_pic TEXT,
        company_id TEXT,
        hourly_wage REAL DEFAULT 25.0,
        created_at TEXT
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS companies (
        id TEXT PRIMARY KEY,
        name TEXT,
        owner_id TEXT,
        address TEXT
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS join_requests (
        id TEXT PRIMARY KEY,
        user_id TEXT,
        company_id TEXT,
        status TEXT DEFAULT 'pending',
        created_at TEXT
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS messages (
        id TEXT PRIMARY KEY,
        from_id TEXT,
        to_id TEXT,
        text TEXT,
        created_at TEXT
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS posts (
        id TEXT PRIMARY KEY,
        user_id TEXT,
        text TEXT,
        photo TEXT,
        likes INTEGER DEFAULT 0,
        created_at TEXT
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS comments (
        id TEXT PRIMARY KEY,
        post_id TEXT,
        user_id TEXT,
        text TEXT,
        created_at TEXT
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS baustellen (
        id TEXT PRIMARY KEY,
        name TEXT,
        company_id TEXT,
        address TEXT,
        created_by TEXT
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS materials (
        id TEXT PRIMARY KEY,
        name TEXT,
        price REAL,
        unit TEXT
    )''')
    # Seed materials
    materials = [
        ('Ziegel', 0.45, 'Stück'), ('Mörtel', 12.0, 'kg'), ('Beton', 95.0, 'm³'),
        ('Fliesen', 25.0, 'm²'), ('Kleber', 1.2, 'kg'), ('Farbe', 8.0, 'l'),
        ('Holz', 450.0, 'm³'), ('Kabel', 1.5, 'm'), ('Estrich', 180.0, 'm³')
    ]
    for m in materials:
        c.execute('INSERT OR IGNORE INTO materials (id, name, price, unit) VALUES (?, ?, ?, ?)', 
                  (str(uuid.uuid4()), m[0], m[1], m[2]))
    conn.commit()
    conn.close()

init_db()

# Load gewerke
with open('data/gewerke.json') as f:
    GEWERKE = json.load(f)

@app.route('/')
def index():
    return send_from_directory('public', 'index.html')

@app.route('/api/register', methods=['POST'])
def register():
    data = request.json
    phone = data.get('phone')
    email = data.get('email')
    pin = data.get('pin')
    pin2 = data.get('pin2')
    role = data.get('role')
    name = data.get('name', '')
    if pin != pin2 or not pin or len(pin) < 4:
        return jsonify({'error': 'PIN stimmt nicht überein oder zu kurz'}), 400
    if not phone or not email:
        return jsonify({'error': 'Handynummer und E-Mail erforderlich'}), 400
    pin_hash = bcrypt.hashpw(pin.encode(), bcrypt.gensalt()).decode()
    user_id = str(uuid.uuid4())
    conn = get_db()
    try:
        conn.execute('INSERT INTO users (id, phone, email, pin_hash, role, name, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)',
                     (user_id, phone, email, pin_hash, role, name, datetime.now().isoformat()))
        conn.commit()
    except sqlite3.IntegrityError:
        return jsonify({'error': 'Handynummer oder E-Mail bereits registriert'}), 400
    finally:
        conn.close()
    return jsonify({'user_id': user_id, 'message': 'Registriert'})

@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    phone = data.get('phone')
    pin = data.get('pin')
    conn = get_db()
    user = conn.execute('SELECT * FROM users WHERE phone = ?', (phone,)).fetchone()
    conn.close()
    if not user or not bcrypt.checkpw(pin.encode(), user['pin_hash'].encode()):
        return jsonify({'error': 'Falsche Daten'}), 401
    return jsonify(dict(user))

@app.route('/api/gewerke')
def get_gewerke():
    return jsonify(GEWERKE)

@app.route('/api/calculate', methods=['POST'])
def calculate():
    data = request.json
    gewerk_id = data.get('gewerk_id')
    taet_id = data.get('taet_id')
    menge = float(data.get('menge', 0))
    team = int(data.get('team', 2))
    wage = float(data.get('wage', 25))
    # Find activity
    activity = None
    for g in GEWERKE:
        if g['id'] == gewerk_id:
            for t in g['taetigkeiten']:
                if t['id'] == taet_id:
                    activity = t
                    break
    if not activity:
        return jsonify({'error': 'Tätigkeit nicht gefunden'}), 404
    manhours = activity['zeit_pro_einheit'] * menge
    calendar_hours = manhours / max(team, 1)
    material_cost = 0
    materials_list = []
    for m in activity.get('material', []):
        cost = m['menge_pro_einheit'] * menge * m['preis']
        material_cost += cost
        materials_list.append({**m, 'total_cost': round(cost, 2), 'total_menge': round(m['menge_pro_einheit'] * menge, 2)})
    labor_cost = manhours * wage
    total = material_cost + labor_cost
    best_team = 2 if menge < 50 else 3 if menge < 200 else 4
    return jsonify({
        'material_cost': round(material_cost, 2),
        'labor_cost': round(labor_cost, 2),
        'total': round(total, 2),
        'manhours': round(manhours, 2),
        'calendar_hours': round(calendar_hours, 2),
        'best_team': best_team,
        'materials': materials_list,
        'einheit': activity['einheit']
    })

@app.route('/api/users/search')
def search_users():
    q = request.args.get('q', '')
    conn = get_db()
    users = conn.execute('SELECT id, name, role, work FROM users WHERE name LIKE ? OR phone LIKE ? LIMIT 20', 
                         (f'%{q}%', f'%{q}%')).fetchall()
    conn.close()
    return jsonify([dict(u) for u in users])

@app.route('/api/messages', methods=['POST'])
def send_message():
    data = request.json
    msg_id = str(uuid.uuid4())
    conn = get_db()
    conn.execute('INSERT INTO messages (id, from_id, to_id, text, created_at) VALUES (?, ?, ?, ?, ?)',
                 (msg_id, data['from_id'], data['to_id'], data['text'], datetime.now().isoformat()))
    conn.commit()
    conn.close()
    return jsonify({'id': msg_id})

@app.route('/api/messages/<user_id>')
def get_messages(user_id):
    other = request.args.get('other')
    conn = get_db()
    msgs = conn.execute('''SELECT * FROM messages WHERE (from_id=? AND to_id=?) OR (from_id=? AND to_id=?) ORDER BY created_at''',
                        (user_id, other, other, user_id)).fetchall()
    conn.close()
    return jsonify([dict(m) for m in msgs])

@app.route('/api/profile/<user_id>', methods=['GET', 'PUT'])
def profile(user_id):
    conn = get_db()
    if request.method == 'PUT':
        data = request.json
        conn.execute('''UPDATE users SET name=?, age=?, gender=?, work=?, hobbies=?, hourly_wage=? WHERE id=?''',
                     (data.get('name'), data.get('age'), data.get('gender'), data.get('work'), data.get('hobbies'), data.get('hourly_wage', 25), user_id))
        conn.commit()
    user = conn.execute('SELECT * FROM users WHERE id=?', (user_id,)).fetchone()
    conn.close()
    return jsonify(dict(user) if user else {})

@app.route('/api/posts', methods=['POST'])
def create_post():
    data = request.json
    post_id = str(uuid.uuid4())
    conn = get_db()
    conn.execute('INSERT INTO posts (id, user_id, text, photo, created_at) VALUES (?, ?, ?, ?, ?)',
                 (post_id, data['user_id'], data.get('text',''), data.get('photo'), datetime.now().isoformat()))
    conn.commit()
    conn.close()
    return jsonify({'id': post_id})

@app.route('/api/posts')
def get_posts():
    conn = get_db()
    posts = conn.execute('SELECT p.*, u.name FROM posts p JOIN users u ON p.user_id = u.id ORDER BY created_at DESC LIMIT 50').fetchall()
    conn.close()
    return jsonify([dict(p) for p in posts])

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
