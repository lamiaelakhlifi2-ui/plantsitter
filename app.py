from flask import Flask, render_template, request, redirect, session, flash
import sqlite3

app = Flask(__name__)
app.secret_key = "parola_segreta"

@app.route("/messaggi")
def messaggi():
    if "username" not in session:
        return redirect("/login")

    conn = sqlite3.connect("plantsitting.db")

    utenti = conn.execute(
        "SELECT id, username, ruolo FROM utenti WHERE id != ?",
        (session["user_id"],)
    ).fetchall()

    utenti_con_notifiche = []
    for u in utenti:
        non_letti = conn.execute(
            """SELECT COUNT(*) FROM messaggi 
               WHERE mittente_id = ? 
               AND destinatario_id = ? 
               AND letto = 0""",
            (u[0], session["user_id"])
        ).fetchone()[0]

        utenti_con_notifiche.append({
            "id":        u[0],
            "username":  u[1],
            "ruolo":     u[2],
            "non_letti": non_letti
        })

    conn.close()

    return render_template("messaggi.html", utenti=utenti_con_notifiche)





# ══════════════════════════════════════════
# HOME
# ══════════════════════════════════════════
@app.route("/")
def home():
    return render_template("index.html")


# ══════════════════════════════════════════
# LOGIN
# ══════════════════════════════════════════
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        conn = sqlite3.connect("plantsitting.db")
        user = conn.execute(
            "SELECT id, ruolo FROM utenti WHERE username=? AND password=?",
            (username, password)
        ).fetchone()
        conn.close()
        if user:
            session["user_id"]  = user[0]
            session["username"] = username
            session["ruolo"]    = user[1]
            flash("Benvenuto/a!", "success")
            return redirect("/dashboard")
        else:
            flash("Credenziali errate!", "error")
    return render_template("login.html")


# ══════════════════════════════════════════
# REGISTRAZIONE
# ══════════════════════════════════════════
@app.route("/registrazione", methods=["GET", "POST"])
def registrazione():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        ruolo    = request.form["ruolo"]
        conn = sqlite3.connect("plantsitting.db")
        esiste = conn.execute(
            "SELECT id FROM utenti WHERE username=?", (username,)
        ).fetchone()
        if esiste:
            conn.close()
            flash("Username già esistente, scegline un altro!", "error")
        else:
            conn.execute(
                "INSERT INTO utenti(username, password, ruolo) VALUES (?,?,?)",
                (username, password, ruolo)
            )
            conn.commit()
            conn.close()
            flash("Registrazione completata! Accedi ora.", "success")
            return redirect("/login")
    return render_template("registrazione.html")


# ══════════════════════════════════════════
# DASHBOARD
# ══════════════════════════════════════════
@app.route("/dashboard")
def dashboard():
    if "username" not in session:
        return redirect("/login")

    conn = sqlite3.connect("plantsitting.db")

    # conta messaggi non letti
    msg_non_letti = conn.execute(
        "SELECT COUNT(*) FROM messaggi WHERE destinatario_id=? AND letto=0",
        (session["user_id"],)
    ).fetchone()[0]

    conn.close()

    return render_template("dashboard.html",
        username=session["username"],
        ruolo=session["ruolo"],
        msg_non_letti=msg_non_letti
    )


# ══════════════════════════════════════════
# LE MIE PIANTE
# ══════════════════════════════════════════
@app.route("/le_mie_piante")
def le_mie_piante():
    if "username" not in session:
        return redirect("/login")

    conn = sqlite3.connect("plantsitting.db")
    piante = conn.execute(
        "SELECT id, nome, specie, acqua_giorni, note_cura FROM piante WHERE proprietario_id=?",
        (session["user_id"],)
    ).fetchall()
    conn.close()

    return render_template("le_mie_piante.html", piante=piante)


# ══════════════════════════════════════════
# AGGIUNGI PIANTA
# ══════════════════════════════════════════
@app.route("/aggiungi_pianta", methods=["GET", "POST"])
def aggiungi_pianta():
    if "username" not in session:
        return redirect("/login")
    if session["ruolo"] != "Proprietario":
        flash("Solo i Proprietari possono aggiungere piante.", "error")
        return redirect("/dashboard")

    if request.method == "POST":
        nome         = request.form["nome"]
        specie       = request.form["specie"]
        acqua_giorni = request.form["acqua_giorni"]
        note_cura    = request.form["note_cura"]
        conn = sqlite3.connect("plantsitting.db")
        conn.execute(
            "INSERT INTO piante(nome, specie, acqua_giorni, note_cura, proprietario_id) VALUES (?,?,?,?,?)",
            (nome, specie, acqua_giorni, note_cura, session["user_id"])
        )
        conn.commit()
        conn.close()
        flash("Pianta aggiunta!", "success")
        return redirect("/le_mie_piante")

    return render_template("aggiungi_pianta.html")


# ══════════════════════════════════════════
# LOGOUT
# ══════════════════════════════════════════
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


if __name__ == "__main__":
    app.run(debug=True)


    
from flask import Flask
from flask_sqlalchemy import SQLAlchemy