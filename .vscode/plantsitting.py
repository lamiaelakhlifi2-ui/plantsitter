import getpass
import sqlite3
import random
from datetime import datetime, timedelta

DB = "plantsitting.db"
conn = sqlite3.connect(DB)
cur = conn.cursor()

# ────────── CREAZIONE TABELLE ──────────

cur.execute("""
CREATE TABLE IF NOT EXISTS messaggi_foto (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    messaggio_id INTEGER NOT NULL,
    percorso_foto TEXT NOT NULL,
    FOREIGN KEY(messaggio_id) REFERENCES messaggi(id) ON DELETE CASCADE
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS messaggi (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    mittente_id INTEGER,
    destinatario_id INTEGER,
    testo TEXT,
    data_ora TEXT,
    letto INTEGER DEFAULT 0
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS piante (
    id INTEGER PRIMARY KEY,
    nome TEXT,
    specie TEXT,
    acqua_giorni INTEGER,
    note_cura TEXT,
    proprietario_id INTEGER
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS utenti (
    id INTEGER PRIMARY KEY,
    username TEXT UNIQUE,
    password TEXT,
    ruolo TEXT
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS prenotazioni (
    id INTEGER PRIMARY KEY,
    proprietario_id INTEGER,
    plantsitter_id INTEGER,
    pianta_id INTEGER,
    data_inizio TEXT,
    data_fine TEXT,
    stato TEXT DEFAULT 'in attesa'
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS recensioni (
    id INTEGER PRIMARY KEY,
    prenotazione_id INTEGER,
    voto INTEGER,
    commento TEXT
)
""")

conn.commit()

# ────────── POPOLAMENTO INIZIALE PIANTE ──────────
cur.execute("SELECT COUNT(*) FROM piante")
if cur.fetchone()[0] == 0:
    specie = ["Rosa", "Monstera", "Basilico", "Cactus", "Orchidea", "Lavanda"]
    note = ["Innaffia con moderazione", "Luce indiretta", "Molta acqua", "Poca acqua", "Nebulizzare le foglie"]
    for i in range(10):
        cur.execute(
            "INSERT INTO piante(nome, specie, acqua_giorni, note_cura, proprietario_id) VALUES (?, ?, ?, ?, ?)",
            (f"pianta_{i+1}", random.choice(specie), random.randint(1, 7), random.choice(note), None)
        )
    conn.commit()

# ────────── FUNZIONI UTENTI ──────────

def registrazione():
    print("\n── REGISTRAZIONE ──")
    while True:
        username = input("Username: ")
        cur.execute("SELECT * FROM utenti WHERE username=?", (username,))
        if cur.fetchone():
            print("Username già esistente, scegline un altro.")
        else:
            break
    password = getpass.getpass("Password: ")
    print("Ruolo disponibile: Proprietario / Plantsitter")
    ruolo = input("Ruolo: ").strip().capitalize()
    if ruolo not in ["Proprietario", "Plantsitter"]:
        ruolo = "Proprietario"
    cur.execute("INSERT INTO utenti(username, password, ruolo) VALUES (?, ?, ?)", (username, password, ruolo))
    conn.commit()
    print(f"Registrazione completata come {ruolo}!")
    return username, ruolo

def login():
    print("\n── LOGIN ──")
    username = input("Username: ")
    password = getpass.getpass("Password: ")
    cur.execute("SELECT id, ruolo FROM utenti WHERE username=? AND password=?", (username, password))
    result = cur.fetchone()
    if result:
        print(f"Benvenuto/a {username}!")
        return username, result[0], result[1]
    else:
        print("✘ Credenziali errate.")
        return None, None, None

# ────────── GESTIONE PIANTE ──────────

def aggiungi_pianta(user_id):
    print("\n── AGGIUNGI PIANTA ──")
    nome = input("Nome pianta: ")
    specie = input("Specie: ")
    acqua = input("Ogni quanti giorni va innaffiata? ")
    note = input("Note di cura: ")
    cur.execute(
        "INSERT INTO piante(nome, specie, acqua_giorni, note_cura, proprietario_id) VALUES (?, ?, ?, ?, ?)",
        (nome, specie, int(acqua), note, user_id)
    )
    conn.commit()
    print("Pianta aggiunta!")

def mie_piante(user_id):
    cur.execute("SELECT * FROM piante WHERE proprietario_id=?", (user_id,))
    piante = cur.fetchall()
    if not piante:
        print("Nessuna pianta registrata.")
        return
    print("\n── LE TUE PIANTE ──")
    for p in piante:
        print(f"ID:{p[0]} | {p[1]} ({p[2]}) | Acqua ogni {p[3]} giorni | Note: {p[4]}")

# ────────── PRENOTAZIONI ──────────

def crea_prenotazione(user_id):
    print("\n── NUOVA PRENOTAZIONE ──")
    mie_piante(user_id)
    pianta_id = input("ID pianta da affidare: ")

    cur.execute("SELECT id, username FROM utenti WHERE ruolo='Plantsitter'")
    sitters = cur.fetchall()
    if not sitters:
        print("Nessun plantsitter disponibile.")
        return
    print("\nPlantsitter disponibili:")
    for s in sitters:
        print(f"ID:{s[0]} | {s[1]}")
    sitter_id = input("ID plantsitter scelto: ")

    data_inizio = input("Data inizio (gg/mm/aaaa): ")
    data_fine = input("Data fine (gg/mm/aaaa): ")

    cur.execute(
        "INSERT INTO prenotazioni(proprietario_id, plantsitter_id, pianta_id, data_inizio, data_fine) VALUES (?,?,?,?,?)",
        (user_id, int(sitter_id), int(pianta_id), data_inizio, data_fine)
    )
    conn.commit()
    print("Prenotazione inviata!")

def mie_prenotazioni_proprietario(user_id):
    cur.execute("""
        SELECT pr.id, u.username, p.nome, pr.data_inizio, pr.data_fine, pr.stato
        FROM prenotazioni pr
        JOIN utenti u ON pr.plantsitter_id = u.id
        JOIN piante p ON pr.pianta_id = p.id
        WHERE pr.proprietario_id=?
    """, (user_id,))
    rows = cur.fetchall()
    if not rows:
        print("Nessuna prenotazione trovata.")
        return
    print("\n── LE TUE PRENOTAZIONI ──")
    for r in rows:
        print(f"#{r[0]} | Plantsitter: {r[1]} | Pianta: {r[2]} | {r[3]} → {r[4]} | Stato: {r[5]}")

def lascia_recensione(user_id):
    mie_prenotazioni_proprietario(user_id)
    prenotazione_id = input("ID prenotazione da recensire: ")
    voto = int(input("Voto (1-5): "))
    commento = input("Commento: ")
    cur.execute(
        "INSERT INTO recensioni(prenotazione_id, voto, commento) VALUES (?,?,?)",
        (prenotazione_id, voto, commento)
    )
    conn.commit()
    print("Recensione inviata!")

# ────────── LOOP PRINCIPALE ──────────

while True:
    print("\n══ PLANTSITTING APP ══")
    print("1  Registrazione")
    print("2  Login")
    print("0  Esci")
    scelta = input("Scelta: ")
    if scelta == "1":
        username, ruolo = registrazione()
        cur.execute("SELECT id FROM utenti WHERE username=?", (username,))
        user_id = cur.fetchone()[0]
        # qui puoi richiamare menu_proprietario o plantsitter come nel vecchio codice
    elif scelta == "2":
        username, user_id, ruolo = login()
        if username:
            # qui puoi richiamare menu_proprietario o plantsitter come nel vecchio codice
            pass
    elif scelta == "0": 
        break
    else: 
        print("Scelta non valida.")

conn.close()