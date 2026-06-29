import sqlite3

DB_NAME = "database.db"


def get_db():
    conn = sqlite3.connect(DB_NAME, timeout=30.0)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = sqlite3.connect(DB_NAME, timeout=30.0)
    c = conn.cursor()

    # Load schema.sql
    with open("schema.sql", "r") as f:
        c.executescript(f.read())

    # Create default admin
    c.execute("SELECT * FROM users WHERE mobile='9999999999'")
    if not c.fetchone():
        import hashlib
        password = hashlib.sha256("admin123".encode()).hexdigest()

        c.execute(
            "INSERT INTO users(name,mobile,password,role) VALUES(?,?,?,?)",
            ("Admin", "9999999999", password, "admin")
        )

    conn.commit()
    conn.close()