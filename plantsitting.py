import sqlite3
DB = "plantsitting.db"
conn = sqlite3.connect(DB)
cur = conn.cursor()

# Tabelle principali
cur.execute("""
CREATE TABLE IF NOT EXISTS utenti (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE,
    password TEXT,
    ruolo TEXT
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS piante (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT,
    specie TEXT,
    acqua_giorni INTEGER,
    note_cura TEXT,
    proprietario_id INTEGER
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS prenotazioni (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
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
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    prenotazione_id INTEGER,
    voto INTEGER,
    commento TEXT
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
CREATE TABLE IF NOT EXISTS messaggi_foto (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    messaggio_id INTEGER NOT NULL,
    foto_url TEXT NOT NULL,
    FOREIGN KEY(messaggio_id) REFERENCES messaggi(id) ON DELETE CASCADE
)
""")

conn.commit()
conn.close()
print("Database ricreato con tutte le tabelle.")