from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from flask_cors import CORS
import sqlite3
import os
import hashlib
import json
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = 'super_secret_key_change_in_production'
CORS(app)

@app.after_request
def add_security_headers(response):
    response.headers['X-Frame-Options'] = 'SAMEORIGIN'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['Content-Security-Policy'] = "default-src 'self' 'unsafe-inline' 'unsafe-eval' https://fonts.googleapis.com https://fonts.gstatic.com;"
    return response

DB_PATH = 'figuritas.db'
ADMIN_EMAIL = 'facusanlucas@gmail.com'

# ── Stickers list for World Cup 2026 ─────────────────────────────────────────
STICKERS = []

def build_stickers_list():
    global STICKERS
    STICKERS = []
    # FWC stickers (special + intro pages)
    for i in range(1, 21):
        STICKERS.append({'id': f'FWC{str(i).zfill(2)}', 'nombre': f'FIFA World Cup#{i} Intro', 'seccion': 'FIFA World Cup'})
    
    for group, teams in GROUPS.items():
        for team in teams:
            code = TEAM_CODES.get(team, team[:3].upper())
            for i in range(1, 21):  # 20 stickers: 1 to 20
                player_name = get_player_name(team, i)
                num_str = str(i).zfill(2)
                STICKERS.append({
                    'id': f'{code}{num_str}',
                    'nombre': f'{team}#{i} {player_name}'.strip(),
                    'seccion': f'Grupo {group} - {team}'
                })

# Call build_stickers_list after all dicts are defined (GROUPS, TEAM_CODES, REAL_PLAYERS)
# I'll move the call to the end of the global scope in the next chunk.

# Countries (12 groups × 4 teams = 48 teams for 2026)
GROUPS = {
    "A": [
        "Argentina",
        "Francia",
        "Estados Unidos",
        "Sudáfrica"
    ],
    "B": [
        "Brasil",
        "Alemania",
        "Curazao",
        "Túnez"
    ],
    "C": [
        "Colombia",
        "Países Bajos",
        "Haití",
        "Australia"
    ],
    "D": [
        "Ecuador",
        "Noruega",
        "Panamá",
        "Irak"
    ],
    "E": [
        "Paraguay",
        "Portugal",
        "Argelia",
        "Irán"
    ],
    "F": [
        "Uruguay",
        "Escocia",
        "Cabo Verde",
        "Japón"
    ],
    "G": [
        "Austria",
        "España",
        "RD Congo",
        "Jordania"
    ],
    "H": [
        "Bélgica",
        "Suecia",
        "Costa de Marfil",
        "Corea del Sur"
    ],
    "I": [
        "Bosnia y Herzegovina",
        "Suiza",
        "Egipto",
        "Qatar"
    ],
    "J": [
        "Croacia",
        "Turquía",
        "Ghana",
        "Arabia Saudita"
    ],
    "K": [
        "Chequia",
        "Canadá",
        "Marruecos",
        "Uzbekistán"
    ],
    "L": [
        "Inglaterra",
        "México",
        "Senegal",
        "Nueva Zelanda"
    ]
}

TEAM_CODES = {
    "Argentina": "ARG",
    "Brasil": "BRA",
    "Colombia": "COL",
    "Ecuador": "ECU",
    "Paraguay": "PAR",
    "Uruguay": "URU",
    "Austria": "AUT",
    "Bélgica": "BEL",
    "Bosnia y Herzegovina": "BIH",
    "Croacia": "CRO",
    "Chequia": "CZE",
    "Inglaterra": "ENG",
    "Francia": "FRA",
    "Alemania": "GER",
    "Países Bajos": "NED",
    "Noruega": "NOR",
    "Portugal": "POR",
    "Escocia": "SCO",
    "España": "ESP",
    "Suecia": "SWE",
    "Suiza": "SUI",
    "Turquía": "TUR",
    "Canadá": "CAN",
    "México": "MEX",
    "Estados Unidos": "USA",
    "Curazao": "CUW",
    "Haití": "HAI",
    "Panamá": "PAN",
    "Argelia": "ALG",
    "Cabo Verde": "CPV",
    "RD Congo": "COD",
    "Costa de Marfil": "CIV",
    "Egipto": "EGY",
    "Ghana": "GHA",
    "Marruecos": "MAR",
    "Senegal": "SEN",
    "Sudáfrica": "RSA",
    "Túnez": "TUN",
    "Australia": "AUS",
    "Irak": "IRQ",
    "Irán": "IRN",
    "Japón": "JPN",
    "Jordania": "JOR",
    "Corea del Sur": "KOR",
    "Qatar": "QAT",
    "Arabia Saudita": "KSA",
    "Uzbekistán": "UZB",
    "Nueva Zelanda": "NZL"
}

def get_player_name(team, sticker_num):
    # sticker_num is 1 to 20
    if team in REAL_PLAYERS:
        arr = REAL_PLAYERS[team]
        if sticker_num == 1: return arr[1]  # Escudo
        if sticker_num == 13: return arr[0] # Foto de Equipo
        if sticker_num < 13: 
            return arr[sticker_num] if sticker_num < len(arr) else ""
        return arr[sticker_num - 1] if (sticker_num - 1) < len(arr) else ""
    
    # Procedural generation for teams not fully mapped
    if sticker_num == 1: return 'Escudo'
    if sticker_num == 13: return 'Foto de Equipo'
    return "" # No more "Jugador X" labels

build_stickers_list()

# ── Database setup ────────────────────────────────────────────────────────────
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()

    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        lote TEXT NOT NULL,
        nombre TEXT NOT NULL,
        apellido TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS stickers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        sticker_id TEXT NOT NULL,
        estado TEXT NOT NULL CHECK(estado IN ('tengo', 'me_falta', 'repetida')),
        cantidad INTEGER DEFAULT 1,
        FOREIGN KEY(user_id) REFERENCES users(id),
        UNIQUE(user_id, sticker_id)
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        from_user_id INTEGER NOT NULL,
        to_user_id INTEGER,
        room TEXT DEFAULT 'general',
        content TEXT NOT NULL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(from_user_id) REFERENCES users(id)
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS trades (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        from_user_id INTEGER NOT NULL,
        to_user_id INTEGER NOT NULL,
        from_stickers TEXT NOT NULL,
        to_stickers TEXT NOT NULL,
        status TEXT DEFAULT 'pending' CHECK(status IN ('pending', 'accepted', 'rejected', 'cancelled')),
        message TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(from_user_id) REFERENCES users(id),
        FOREIGN KEY(to_user_id) REFERENCES users(id)
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS juntadas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        titulo TEXT NOT NULL,
        descripcion TEXT,
        fecha TEXT NOT NULL,
        lugar TEXT NOT NULL,
        created_by INTEGER NOT NULL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(created_by) REFERENCES users(id)
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS juntada_rsvp (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        juntada_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        status TEXT DEFAULT 'going',
        FOREIGN KEY(juntada_id) REFERENCES juntadas(id),
        FOREIGN KEY(user_id) REFERENCES users(id),
        UNIQUE(juntada_id, user_id)
    )''')

    conn.commit()
    conn.close()

def hash_password(password):
    return generate_password_hash(password)

def check_password(hashed, password):
    if hashed.startswith('pbkdf2:') or hashed.startswith('scrypt:'):
        return check_password_hash(hashed, password)
    return hashed == hashlib.sha256(password.encode()).hexdigest()

# ── Auth routes ───────────────────────────────────────────────────────────────
@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return render_template('index.html')

@app.route('/register', methods=['POST'])
def register():
    data = request.json
    lote = data.get('lote', '').strip()
    nombre = data.get('nombre', '').strip()
    apellido = data.get('apellido', '').strip()
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')

    if not all([lote, nombre, apellido, email, password]):
        return jsonify({'success': False, 'error': 'Todos los campos son requeridos'})

    conn = get_db()
    try:
        conn.execute(
            'INSERT INTO users (lote, nombre, apellido, email, password_hash) VALUES (?, ?, ?, ?, ?)',
            (lote, nombre, apellido, email, hash_password(password))
        )
        conn.commit()
        user = conn.execute('SELECT * FROM users WHERE email = ?', (email,)).fetchone()
        session['user_id'] = user['id']
        session['email'] = email
        session['nombre'] = nombre
        session['lote'] = lote
        return jsonify({'success': True})
    except sqlite3.IntegrityError:
        return jsonify({'success': False, 'error': 'El email ya está registrado'})
    finally:
        conn.close()

@app.route('/login', methods=['POST'])
def login():
    data = request.json
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')

    conn = get_db()
    user = conn.execute('SELECT * FROM users WHERE email = ?', (email,)).fetchone()
    
    if user and check_password(user['password_hash'], password):
        # Update hash if it was legacy
        if not user['password_hash'].startswith('pbkdf2:') and not user['password_hash'].startswith('scrypt:'):
            conn.execute('UPDATE users SET password_hash = ? WHERE id = ?', (hash_password(password), user['id']))
            conn.commit()
            
        session['user_id'] = user['id']
        session['email'] = email
        session['nombre'] = user['nombre']
        session['lote'] = user['lote']
        return jsonify({'success': True, 'is_admin': email == ADMIN_EMAIL})
    return jsonify({'success': False, 'error': 'Email o contraseña incorrectos'})

def hash_password(password):
    return generate_password_hash(password)

def check_password(hashed, password):
    if hashed.startswith('pbkdf2:') or hashed.startswith('scrypt:'):
        return check_password_hash(hashed, password)
    return hashed == hashlib.sha256(password.encode()).hexdigest()

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

@app.route('/api/account', methods=['DELETE'])
def delete_account():
    if 'user_id' not in session:
        return jsonify({'error': 'No autenticado'}), 401
    uid = session['user_id']
    conn = get_db()
    conn.execute('DELETE FROM stickers WHERE user_id = ?', (uid,))
    conn.execute('DELETE FROM juntada_rsvp WHERE user_id = ?', (uid,))
    conn.execute('DELETE FROM trades WHERE from_user_id = ? OR to_user_id = ?', (uid, uid))
    conn.execute('DELETE FROM messages WHERE from_user_id = ?', (uid,))
    conn.execute('DELETE FROM juntadas WHERE created_by = ?', (uid,))
    conn.execute('DELETE FROM users WHERE id = ?', (uid,))
    conn.commit()
    conn.close()
    session.clear()
    return jsonify({'success': True})

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    return render_template('dashboard.html',
        nombre=session['nombre'],
        lote=session['lote'],
        is_admin=(session['email'] == ADMIN_EMAIL)
    )

# ── Stickers API ──────────────────────────────────────────────────────────────
@app.route('/api/stickers', methods=['GET'])
def get_all_stickers():
    # Force rebuild if someone hit this and it's old format (quick fix for cache)
    if not STICKERS or STICKERS[0]['id'].endswith('00'):
        build_stickers_list()
    return jsonify(STICKERS)

# Moved build_stickers_list up to line 228

@app.route('/api/mis-figuritas', methods=['GET'])
def get_my_stickers():
    if 'user_id' not in session:
        return jsonify({'error': 'No autenticado'}), 401
    conn = get_db()
    rows = conn.execute(
        'SELECT sticker_id, estado, cantidad FROM stickers WHERE user_id = ?',
        (session['user_id'],)
    ).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route('/api/mis-figuritas', methods=['POST'])
def update_sticker():
    if 'user_id' not in session:
        return jsonify({'error': 'No autenticado'}), 401
    data = request.json
    sticker_id = data.get('sticker_id')
    estado = data.get('estado')  # 'tengo', 'me_falta', 'repetida', or null to delete
    cantidad = data.get('cantidad', 1)

    conn = get_db()
    if estado is None:
        conn.execute(
            'DELETE FROM stickers WHERE user_id = ? AND sticker_id = ?',
            (session['user_id'], sticker_id)
        )
    else:
        conn.execute('''INSERT INTO stickers (user_id, sticker_id, estado, cantidad)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(user_id, sticker_id) DO UPDATE SET estado=excluded.estado, cantidad=excluded.cantidad''',
            (session['user_id'], sticker_id, estado, cantidad)
        )
    conn.commit()
    conn.close()
    return jsonify({'success': True})

@app.route('/api/usuarios', methods=['GET'])
def get_users():
    if 'user_id' not in session:
        return jsonify({'error': 'No autenticado'}), 401
    conn = get_db()
    users = conn.execute(
        'SELECT id, lote, nombre, apellido, email FROM users WHERE id != ?',
        (session['user_id'],)
    ).fetchall()
    result = []
    for u in users:
        stickers = conn.execute(
            'SELECT sticker_id, estado, cantidad FROM stickers WHERE user_id = ?',
            (u['id'],)
        ).fetchall()
        result.append({
            'id': u['id'],
            'lote': u['lote'],
            'nombre': u['nombre'],
            'apellido': u['apellido'],
            'email': u['email'],
            'stickers': [dict(s) for s in stickers]
        })
    conn.close()
    return jsonify(result)

@app.route('/api/usuario/<int:user_id>/figuritas', methods=['GET'])
def get_user_stickers(user_id):
    if 'user_id' not in session:
        return jsonify({'error': 'No autenticado'}), 401
    conn = get_db()
    user = conn.execute('SELECT id, lote, nombre, apellido FROM users WHERE id = ?', (user_id,)).fetchone()
    stickers = conn.execute(
        'SELECT sticker_id, estado, cantidad FROM stickers WHERE user_id = ?', (user_id,)
    ).fetchall()
    conn.close()
    if not user:
        return jsonify({'error': 'Usuario no encontrado'}), 404
    return jsonify({'user': dict(user), 'stickers': [dict(s) for s in stickers]})

# ── Messages API ──────────────────────────────────────────────────────────────
@app.route('/api/my_pms', methods=['GET'])
def get_my_pms():
    if 'user_id' not in session:
        return jsonify({'error': 'No autenticado'}), 401
    conn = get_db()
    uid = str(session['user_id'])
    rooms = conn.execute('''
        SELECT DISTINCT room 
        FROM messages 
        WHERE room LIKE 'pm_%' AND (
            room LIKE ? OR room LIKE ? OR room = ?
        )
    ''', (f'pm_{uid}_%', f'pm_%_{uid}', f'pm_{uid}_{uid}')).fetchall()
    
    result = []
    for r in rooms:
        room = r['room']
        parts = room.split('_')
        if len(parts) == 3:
            other_id = parts[1] if parts[2] == str(uid) else parts[2]
            other_user = conn.execute('SELECT id, nombre, apellido FROM users WHERE id = ?', (other_id,)).fetchone()
            if other_user:
                result.append({'room': room, 'user': dict(other_user)})
    conn.close()
    return jsonify(result)

@app.route('/api/messages/<room>', methods=['GET'])
def get_messages(room):
    if 'user_id' not in session:
        return jsonify({'error': 'No autenticado'}), 401
    conn = get_db()
    msgs = conn.execute('''
        SELECT m.id, m.content, m.created_at, m.room,
               u.nombre, u.apellido, u.lote, u.id as user_id
        FROM messages m
        JOIN users u ON m.from_user_id = u.id
        WHERE m.room = ?
        ORDER BY m.created_at DESC LIMIT 100
    ''', (room,)).fetchall()
    conn.close()
    return jsonify([dict(m) for m in reversed(msgs)])

@app.route('/api/messages', methods=['POST'])
def send_message():
    if 'user_id' not in session:
        return jsonify({'error': 'No autenticado'}), 401
    data = request.json
    content = data.get('content', '').strip()
    room = data.get('room', 'general')
    if not content:
        return jsonify({'error': 'Mensaje vacío'})
    conn = get_db()
    conn.execute(
        'INSERT INTO messages (from_user_id, room, content) VALUES (?, ?, ?)',
        (session['user_id'], room, content)
    )
    conn.commit()
    conn.close()
    return jsonify({'success': True})

@app.route('/api/messages/<int:msg_id>', methods=['DELETE'])
def delete_message(msg_id):
    if 'user_id' not in session:
        return jsonify({'error': 'No autenticado'}), 401
    conn = get_db()
    msg = conn.execute('SELECT from_user_id FROM messages WHERE id = ?', (msg_id,)).fetchone()
    if not msg:
        conn.close()
        return jsonify({'error': 'No encontrado'}), 404
    if msg['from_user_id'] != session['user_id'] and session.get('email') != ADMIN_EMAIL:
        conn.close()
        return jsonify({'error': 'No autorizado'}), 403
    
    conn.execute('DELETE FROM messages WHERE id = ?', (msg_id,))
    conn.commit()
    conn.close()
    return jsonify({'success': True})

# ── Trades API ────────────────────────────────────────────────────────────────
@app.route('/api/trades', methods=['GET'])
def get_trades():
    if 'user_id' not in session:
        return jsonify({'error': 'No autenticado'}), 401
    conn = get_db()
    trades = conn.execute('''
        SELECT t.*, 
               fu.nombre as from_nombre, fu.apellido as from_apellido, fu.lote as from_lote,
               tu.nombre as to_nombre, tu.apellido as to_apellido, tu.lote as to_lote
        FROM trades t
        JOIN users fu ON t.from_user_id = fu.id
        JOIN users tu ON t.to_user_id = tu.id
        WHERE t.from_user_id = ? OR t.to_user_id = ?
        ORDER BY t.created_at DESC
    ''', (session['user_id'], session['user_id'])).fetchall()
    conn.close()
    return jsonify([dict(t) for t in trades])

@app.route('/api/trades', methods=['POST'])
def create_trade():
    if 'user_id' not in session:
        return jsonify({'error': 'No autenticado'}), 401
    data = request.json
    to_user_id = data.get('to_user_id')
    from_stickers = json.dumps(data.get('from_stickers', []))
    to_stickers = json.dumps(data.get('to_stickers', []))
    message = data.get('message', '')

    conn = get_db()
    conn.execute('''INSERT INTO trades (from_user_id, to_user_id, from_stickers, to_stickers, message)
        VALUES (?, ?, ?, ?, ?)''',
        (session['user_id'], to_user_id, from_stickers, to_stickers, message)
    )
    conn.commit()
    conn.close()
    return jsonify({'success': True})

@app.route('/api/trades/<int:trade_id>', methods=['PATCH'])
def update_trade(trade_id):
    if 'user_id' not in session:
        return jsonify({'error': 'No autenticado'}), 401
    data = request.json
    status = data.get('status')
    conn = get_db()
    trade = conn.execute('SELECT * FROM trades WHERE id = ?', (trade_id,)).fetchone()
    if not trade:
        return jsonify({'error': 'No encontrado'}), 404
    if trade['to_user_id'] != session['user_id'] and trade['from_user_id'] != session['user_id']:
        return jsonify({'error': 'Sin permiso'}), 403
    conn.execute('UPDATE trades SET status = ? WHERE id = ?', (status, trade_id))
    conn.commit()
    conn.close()
    return jsonify({'success': True})

# ── Juntadas API ──────────────────────────────────────────────────────────────
@app.route('/api/juntadas', methods=['GET'])
def get_juntadas():
    if 'user_id' not in session:
        return jsonify({'error': 'No autenticado'}), 401
    conn = get_db()
    juntadas = conn.execute('''
        SELECT j.*, u.nombre as creator_nombre, u.apellido as creator_apellido,
               COUNT(r.id) as asistentes
        FROM juntadas j
        JOIN users u ON j.created_by = u.id
        LEFT JOIN juntada_rsvp r ON j.id = r.juntada_id AND r.status = 'going'
        GROUP BY j.id
        ORDER BY j.fecha ASC
    ''').fetchall()
    result = []
    for j in juntadas:
        d = dict(j)
        rsvp = conn.execute(
            'SELECT status FROM juntada_rsvp WHERE juntada_id = ? AND user_id = ?',
            (j['id'], session['user_id'])
        ).fetchone()
        d['my_rsvp'] = rsvp['status'] if rsvp else None
        result.append(d)
    conn.close()
    return jsonify(result)

@app.route('/api/juntadas', methods=['POST'])
def create_juntada():
    if 'user_id' not in session:
        return jsonify({'error': 'No autenticado'}), 401
    if session['email'] != ADMIN_EMAIL:
        return jsonify({'error': 'Sin permisos de admin'}), 403
    data = request.json
    conn = get_db()
    conn.execute('''INSERT INTO juntadas (titulo, descripcion, fecha, lugar, created_by)
        VALUES (?, ?, ?, ?, ?)''',
        (data['titulo'], data.get('descripcion', ''), data['fecha'], data['lugar'], session['user_id'])
    )
    conn.commit()
    conn.close()
    return jsonify({'success': True})

@app.route('/api/juntadas/<int:juntada_id>/rsvp', methods=['POST'])
def rsvp_juntada(juntada_id):
    if 'user_id' not in session:
        return jsonify({'error': 'No autenticado'}), 401
    data = request.json
    status = data.get('status', 'going')
    conn = get_db()
    conn.execute('''INSERT INTO juntada_rsvp (juntada_id, user_id, status)
        VALUES (?, ?, ?)
        ON CONFLICT(juntada_id, user_id) DO UPDATE SET status=excluded.status''',
        (juntada_id, session['user_id'], status)
    )
    conn.commit()
    conn.close()
    return jsonify({'success': True})

@app.route('/api/session', methods=['GET'])
def get_session():
    if 'user_id' not in session:
        return jsonify({'authenticated': False})
    return jsonify({
        'authenticated': True,
        'user_id': session['user_id'],
        'nombre': session['nombre'],
        'lote': session['lote'],
        'email': session['email'],
        'is_admin': session['email'] == ADMIN_EMAIL
    })

if __name__ == '__main__':
    init_db()
    print("Figuritas del Mundial 2026 corriendo en http://localhost:5000")
    app.run(debug=True, host='0.0.0.0', port=5000)

