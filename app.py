# app.py – versione completa con chat e foto
from flask import Flask, jsonify, render_template, request, redirect, session, flash, url_for
import sqlite3
from datetime import datetime
import os
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "parola_segreta"
DB = "plantsitting.db"

# ────────── CARTELLA UPLOAD FOTO ──────────
UPLOAD_FOLDER = "static/uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif"}
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

# ────────── I CONNESSIONE DB ──────────
def get_db_connection():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn



# ────────── RICERCA UTENTI ──────────
@app.route("/cerca_utenti", methods=["GET", "POST"])
def cerca_utenti():
    if "user_id" not in session:
        return redirect("/login")
    
    risultati = []
    query = ""
    
    if request.method == "POST":
        query = request.form.get("query", "").strip()
        if query:
            conn = get_db_connection()
            risultati = conn.execute(
                "SELECT id, username, ruolo FROM utenti WHERE username LIKE ? AND id != ?",
                (f"%{query}%", session["user_id"])
            ).fetchall()
            conn.close()
    
    return render_template("cerca_utenti.html", risultati=risultati, query=query)

# ────────── PROFILO UTENTE ──────────
@app.route("/profilo/<int:user_id>")
def profilo(user_id):
    if "user_id" not in session:
        return redirect("/login")
    
    conn = get_db_connection()
    utente = conn.execute(
        "SELECT id, username, ruolo FROM utenti WHERE id=?",
        (user_id,)
    ).fetchone()
    
    piante = conn.execute(
        "SELECT id, nome, specie FROM piante WHERE proprietario_id=?",
        (user_id,)
    ).fetchall()
    
    conn.close()
    
    if not utente:
        flash("Utente non trovato.", "error")
        return redirect("/cerca_utenti")
    
    return render_template("profilo.html", utente=utente, piante=piante)

# ────────── INVIO MESSAGGIO DAL PROFILO ──────────
@app.route("/invia_messaggio_profilo", methods=["POST"])
def invia_messaggio_profilo():
    if "user_id" not in session:
        return redirect("/login")
    
    destinatario_id = request.form.get("destinatario_id")
    testo = request.form.get("testo", "").strip()
    
    if not testo or not destinatario_id:
        flash("Messaggio vuoto o destinatario mancante!", "error")
        return redirect(request.referrer)
    
    conn = get_db_connection()
    conn.execute(
        "INSERT INTO messaggi (mittente_id, destinatario_id, testo, letto, data_ora) VALUES (?, ?, ?, 0, ?)",
        (session["user_id"], destinatario_id, testo, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    )
    conn.commit()
    conn.close()
    
    flash("Messaggio inviato!", "success")
    return redirect(request.referrer)

# ────────── HOME ──────────
@app.route("/")
def home():
    return render_template("index.html")

# ────────── LOGIN ──────────
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        conn = get_db_connection()
        user = conn.execute(
            "SELECT id, ruolo FROM utenti WHERE username=? AND password=?",
            (username, password)
        ).fetchone()
        conn.close()
        if user:
            session["user_id"]  = user["id"]
            session["username"] = username
            session["ruolo"]    = user["ruolo"]
            flash("Benvenuto/a!", "success")
            return redirect("/dashboard")
        else:
            flash("Credenziali errate!", "error")
    return render_template("login.html")

# ────────── REGISTRAZIONE ──────────
@app.route("/registrazione", methods=["GET", "POST"])
def registrazione():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        ruolo    = request.form["ruolo"]
        conn = get_db_connection()
        esiste = conn.execute(
            "SELECT id FROM utenti WHERE username=?", (username,)
        ).fetchone()
        if esiste:
            flash("Username già esistente, scegline un altro!", "error")
        else:
            conn.execute(
                "INSERT INTO utenti(username, password, ruolo) VALUES (?,?,?)",
                (username, password, ruolo)
            )
            conn.commit()
            flash("Registrazione completata! Accedi ora.", "success")
            conn.close()
            return redirect("/login")
        conn.close()
    return render_template("registrazione.html")

# ────────── DASHBOARD ──────────
@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect("/login")
    conn = get_db_connection()
    msg_non_letti = conn.execute(
        "SELECT COUNT(*) FROM messaggi WHERE destinatario_id=? AND letto=0",
        (session["user_id"],)
    ).fetchone()[0]
    conn.close()
    return render_template(
        "dashboard.html",
        username=session["username"],
        ruolo=session["ruolo"],
        msg_non_letti=msg_non_letti
    )

# ────────── LE MIE PIANTE ──────────
@app.route("/le_mie_piante")
def le_mie_piante():
    if "user_id" not in session:
        return redirect("/login")
    conn = get_db_connection()
    piante = conn.execute(
        "SELECT id, nome, specie, acqua_giorni, note_cura FROM piante WHERE proprietario_id=?",
        (session["user_id"],)
    ).fetchall()
    conn.close()
    return render_template("le_mie_piante.html", piante=piante)

# ────────── AGGIUNGI PIANTA ──────────
@app.route("/aggiungi_pianta", methods=["GET", "POST"])
def aggiungi_pianta():
    if "user_id" not in session:
        return redirect("/login")
    if session["ruolo"] != "Proprietario":
        flash("Solo i Proprietari possono aggiungere piante.", "error")
        return redirect("/dashboard")
    if request.method == "POST":
        nome         = request.form["nome"]
        specie       = request.form["specie"]
        acqua_giorni = request.form["acqua_giorni"]
        note_cura    = request.form["note_cura"]
        conn = get_db_connection()
        conn.execute(
            "INSERT INTO piante(nome, specie, acqua_giorni, note_cura, proprietario_id) VALUES (?,?,?,?,?)",
            (nome, specie, acqua_giorni, note_cura, session["user_id"])
        )
        conn.commit()
        conn.close()
        flash("Pianta aggiunta!", "success")
        return redirect("/le_mie_piante")
    return render_template("aggiungi_pianta.html")

# ────────── MESSAGGI ──────────
@app.route("/messaggi")
def messaggi():
    if "user_id" not in session:
        return redirect("/login")
    conn = get_db_connection()
    utenti = conn.execute(
        "SELECT id, username, ruolo FROM utenti WHERE id != ?",
        (session["user_id"],)
    ).fetchall()
    utenti_con_notifiche = []
    for u in utenti:
        non_letti = conn.execute(
            "SELECT COUNT(*) FROM messaggi WHERE mittente_id=? AND destinatario_id=? AND letto=0",
            (u["id"], session["user_id"])
        ).fetchone()[0]
        utenti_con_notifiche.append({
            "id": u["id"],
            "username": u["username"],
            "ruolo": u["ruolo"],
            "non_letti": non_letti
        })
    conn.close()
    return render_template("messaggi.html", utenti=utenti_con_notifiche)

# ────────── CHAT ──────────
@app.route('/chat/<int:altro_id>')
def chat(altro_id):
    if "user_id" not in session:
        return redirect("/login")
    conn = get_db_connection()
    altro = conn.execute(
        "SELECT id, username FROM utenti WHERE id=?",
        (altro_id,)
    ).fetchone()
    if not altro:
        conn.close()
        flash("Utente non trovato.", "error")
        return redirect("/messaggi")
    messaggi = conn.execute(
    '''SELECT m.testo, m.data_ora, m.mittente_id, f.foto_url
       FROM messaggi m
       LEFT JOIN messaggi_foto f ON m.id = f.messaggio_id
       WHERE (m.mittente_id=? AND m.destinatario_id=?)
          OR (m.mittente_id=? AND m.destinatario_id=?)
       ORDER BY m.data_ora ASC''',
    (session['user_id'], altro_id, altro_id, session['user_id'])
).fetchall()
    conn.execute(
        "UPDATE messaggi SET letto=1 WHERE mittente_id=? AND destinatario_id=? AND letto=0",
        (altro_id, session["user_id"])
    )
    conn.commit()
    conn.close()
    return render_template("chat.html", altro=altro, messaggi=messaggi)

# ────────── API MESSAGGI ──────────
@app.route("/api/messaggi/<int:altro_id>")
def api_messaggi(altro_id):
    if "user_id" not in session:
        return jsonify({"errore": "Non autenticato"}), 401
    conn = get_db_connection()
    rows = conn.execute(
    '''SELECT m.id, m.testo, m.data_ora, m.mittente_id, f.foto_url
       FROM messaggi m
       LEFT JOIN messaggi_foto f ON m.id = f.messaggio_id
       WHERE (m.mittente_id=? AND m.destinatario_id=?) 
          OR (m.mittente_id=? AND m.destinatario_id=?) 
       ORDER BY m.data_ora ASC''',
    (session['user_id'], altro_id, altro_id, session['user_id'])
).fetchall()
    conn.execute(
        "UPDATE messaggi SET letto=1 WHERE mittente_id=? AND destinatario_id=? AND letto=0",
        (altro_id, session["user_id"])
    )
    conn.commit()
    conn.close()
    result = [{"testo": r["testo"], "ts": r["data_ora"], "mittente_id": r["mittente_id"], "foto_url": r["foto_url"]} for r in rows]
    return jsonify(result)

# ────────── INVIA FOTO ──────────
@app.route("/api/invia_foto", methods=["POST"])
def invia_foto():
    if "user_id" not in session:
        return jsonify({"errore": "Non autenticato"}), 401
    if "foto" not in request.files:
        return jsonify({"errore": "Nessun file inviato"}), 400

    foto = request.files["foto"]
    destinatario_id = request.form.get("destinatario_id")
    if not destinatario_id or not foto or not allowed_file(foto.filename):
        return jsonify({"errore": "Dati errati o formato non consentito"}), 400

    filename = secure_filename(f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{foto.filename}")
    path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
    foto.save(path)

    conn = get_db_connection()
    cur = conn.cursor()
    # crea messaggio senza testo
    cur.execute(
        "INSERT INTO messaggi (mittente_id, destinatario_id, testo, letto, data_ora) VALUES (?, ?, ?, 0, ?)",
        (session["user_id"], destinatario_id, "", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    )
    msg_id = cur.lastrowid
    # salva foto
    cur.execute(
        "INSERT INTO messaggi_foto (messaggio_id, foto_url) VALUES (?, ?)",
        (msg_id, url_for('static', filename=f"uploads/{filename}"))
    )
    conn.commit()
    conn.close()

    return jsonify({"successo": "Foto inviata", "foto_url": url_for('static', filename=f"uploads/{filename}")})

# ────────── INVIA MESSAGGIO TESTO ──────────
@app.route('/api/invia_messaggio', methods=['POST'])
def invia_messaggio_api():
    if 'user_id' not in session:
        return jsonify({'errore': 'Non autenticato'}), 401

    data = request.get_json()
    testo = data.get('testo', '').strip()
    destinatario_id = data.get('destinatario_id')

    if not testo or not destinatario_id:
        return jsonify({'errore': 'Dati mancanti'}), 400

    conn = get_db_connection()
    conn.execute(
        'INSERT INTO messaggi (mittente_id, destinatario_id, testo, letto, data_ora) VALUES (?, ?, ?, 0, ?)',
        (session['user_id'], destinatario_id, testo, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    )
    conn.commit()
    conn.close()

    return jsonify({'successo': 'Messaggio inviato'})

# ────────── LOGOUT ──────────
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

# ────────── RUN APP ──────────
if __name__ == "__main__":
    app.run(debug=True)