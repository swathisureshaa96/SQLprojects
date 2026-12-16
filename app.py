import os, re, csv, io, sqlite3
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, Response
from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("COMPANY_DB_PATH", os.path.join(BASE_DIR, "company_rdbms.db"))
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key-before-deployment")
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024

TABLES = ["EMPLOYEE", "DEPARTMENT", "DEPT_LOCATIONS", "PROJECT", "WORKS_ON", "DEPENDENT"]
READ_ONLY_PREFIXES = ("SELECT", "WITH", "PRAGMA", "EXPLAIN")

def connect():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con

def init_db():
    os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    con.executescript("""
    CREATE TABLE IF NOT EXISTS EMPLOYEE (
      Fname TEXT NOT NULL, Minit TEXT, Lname TEXT NOT NULL, Ssn TEXT PRIMARY KEY,
      Bdate TEXT, Address TEXT, Sex TEXT, Salary NUMERIC, Super_ssn TEXT,
      Dno INTEGER NOT NULL
    );
    CREATE TABLE IF NOT EXISTS DEPARTMENT (
      Dname TEXT NOT NULL UNIQUE, Dnumber INTEGER PRIMARY KEY, Mgr_ssn TEXT NOT NULL,
      Mgr_start_date TEXT
    );
    CREATE TABLE IF NOT EXISTS DEPT_LOCATIONS (
      Dnumber INTEGER NOT NULL, Dlocation TEXT NOT NULL,
      PRIMARY KEY (Dnumber,Dlocation)
    );
    CREATE TABLE IF NOT EXISTS PROJECT (
      Pname TEXT NOT NULL UNIQUE, Pnumber INTEGER PRIMARY KEY, Plocation TEXT, Dnum INTEGER NOT NULL
    );
    CREATE TABLE IF NOT EXISTS WORKS_ON (
      Essn TEXT NOT NULL, Pno INTEGER NOT NULL, Hours NUMERIC NOT NULL,
      PRIMARY KEY (Essn,Pno)
    );
    CREATE TABLE IF NOT EXISTS DEPENDENT (
      Essn TEXT NOT NULL, Dependent_name TEXT NOT NULL, Sex TEXT, Bdate TEXT, Relationship TEXT,
      PRIMARY KEY (Essn,Dependent_name)
    );
    CREATE TABLE IF NOT EXISTS APP_USERS (
      id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT NOT NULL UNIQUE,
      password_hash TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    """)
    # Install sample COMPANY data only when the six business tables are empty.
    count = con.execute("SELECT COUNT(*) FROM EMPLOYEE").fetchone()[0]
    if count == 0:
        con.execute("PRAGMA foreign_keys = OFF")
        con.executemany("INSERT INTO EMPLOYEE VALUES (?,?,?,?,?,?,?,?,?,?)", [
          ("John","B","Smith","123456789","1965-01-09","731 Fondren, Houston TX","M",30000,"333445555",5),
          ("Franklin","T","Wong","333445555","1965-12-08","638 Voss, Houston TX","M",40000,"888665555",5),
          ("Alicia","J","Zelaya","999887777","1968-01-19","3321 Castle, Spring TX","F",25000,"987654321",4),
          ("Jennifer","S","Wallace","987654321","1941-06-20","291 Berry, Bellaire TX","F",43000,"888665555",4),
          ("Ramesh","K","Narayan","666884444","1962-09-15","975 Fire Oak, Humble TX","M",38000,"333445555",5),
          ("Joyce","A","English","453453453","1972-07-31","5631 Rice, Houston TX","F",25000,"333445555",5),
          ("Ahmad","V","Jabbar","987987987","1969-03-29","980 Dallas, Houston TX","M",25000,"987654321",4),
          ("James","E","Borg","888665555","1937-11-10","450 Stone, Houston TX","M",55000,None,1)
        ])
        con.executemany("INSERT INTO DEPARTMENT VALUES (?,?,?,?)", [
          ("Research",5,"333445555","1988-05-22"),
          ("Administration",4,"987654321","1995-01-01"),
          ("Headquarters",1,"888665555","1981-06-19")
        ])
        con.executemany("INSERT INTO PROJECT VALUES (?,?,?,?)", [
          ("ProductX",1,"Bellaire",5),("ProductY",2,"Sugarland",5),("ProductZ",3,"Houston",5),
          ("Computerization",10,"Stafford",4),("Reorganization",20,"Houston",1),("Newbenefits",30,"Stafford",4)
        ])
        con.executemany("INSERT INTO WORKS_ON VALUES (?,?,?)", [
          ("123456789",1,32.5),("123456789",2,7.5),("666884444",3,40.0),
          ("453453453",1,20.0),("453453453",2,20.0),("333445555",2,10.0),
          ("333445555",3,10.0),("333445555",10,10.0),("333445555",20,10.0),
          ("999887777",30,30.0),("999887777",10,10.0),("987987987",10,35.0),
          ("987987987",30,5.0),("987654321",30,20.0),("987654321",20,15.0),
          ("888665555",20,16.0)
        ])
        con.executemany("INSERT INTO DEPENDENT VALUES (?,?,?,?,?)", [
          ("333445555","Alice","F","1986-04-04","Daughter"),("333445555","Theodore","M","1983-10-25","Son"),
          ("333445555","Joy","F","1958-05-03","Spouse"),("987654321","Abner","M","1942-02-28","Spouse"),
          ("123456789","Michael","M","1988-01-04","Son"),("123456789","Alice","F","1988-12-30","Daughter"),
          ("123456789","Elizabeth","F","1967-05-05","Spouse")
        ])
        con.executemany("INSERT INTO DEPT_LOCATIONS VALUES (?,?)", [
          (1,"Houston"),(4,"Stafford"),(5,"Bellaire"),(5,"Sugarland"),(5,"Houston")
        ])
        con.execute("PRAGMA foreign_keys = ON")
    con.commit()
    con.close()

def login_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("index"))
        return fn(*args, **kwargs)
    return wrapped

@app.route("/", methods=["GET","POST"])
def index():
    if request.method == "POST":
        action = request.form.get("action")
        username = request.form.get("username","").strip()
        password = request.form.get("password","")
        if not username or not password:
            flash("Enter both username and password.", "error")
        elif action == "register":
            if len(username) < 3 or len(password) < 8:
                flash("Use a username of at least 3 characters and a password of at least 8 characters.", "error")
            else:
                try:
                    with connect() as con:
                        cur = con.execute("INSERT INTO APP_USERS(username,password_hash) VALUES (?,?)",
                                          (username, generate_password_hash(password)))
                        session["user_id"] = cur.lastrowid
                        session["username"] = username
                    return redirect(url_for("dashboard"))
                except sqlite3.IntegrityError:
                    flash("That username already exists. Please sign in.", "error")
        elif action == "login":
            with connect() as con:
                user = con.execute("SELECT * FROM APP_USERS WHERE username=?", (username,)).fetchone()
            if user and check_password_hash(user["password_hash"], password):
                session["user_id"] = user["id"]
                session["username"] = user["username"]
                return redirect(url_for("dashboard"))
            flash("Incorrect login details. Please enter the correct username and password.", "error")
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))

@app.route("/dashboard")
@login_required
def dashboard():
    selected = request.args.get("table", "")
    rows, columns = [], []
    if selected in TABLES:
        with connect() as con:
            cur = con.execute(f'SELECT * FROM "{selected}"')
            columns = [d[0] for d in cur.description]
            rows = [dict(r) for r in cur.fetchall()]
    return render_template("dashboard.html", tables=TABLES, selected=selected,
                           rows=rows, columns=columns, query=request.args.get("query",""),
                           result=None, result_columns=[], error=None)

@app.route("/export/<table>")
@login_required
def export_csv(table):
    if table not in TABLES:
        return "Unknown table", 404
    with connect() as con:
        cur = con.execute(f'SELECT * FROM "{table}"')
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow([d[0] for d in cur.description])
        writer.writerows(cur.fetchall())
    return Response("\\ufeff" + output.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": f"attachment; filename={table.lower()}.csv"})

@app.route("/query", methods=["POST"])
@login_required
def run_query():
    sql = request.form.get("sql","").strip()
    if not sql:
        flash("Enter a SQL query first.", "error")
        return redirect(url_for("dashboard"))
    # A single read-only statement is allowed to protect the shared company database.
    clean = sql.rstrip().rstrip(";").strip()
    if ";" in clean or not clean.upper().startswith(READ_ONLY_PREFIXES):
        flash("For safety, the query console accepts one read-only SELECT, WITH, PRAGMA or EXPLAIN statement.", "error")
        return redirect(url_for("dashboard") + "#query")
    try:
        with connect() as con:
            cur = con.execute(clean)
            if cur.description:
                columns = [d[0] for d in cur.description]
                rows = [dict(r) for r in cur.fetchmany(1000)]
            else:
                columns, rows = [], []
        return render_template("dashboard.html", tables=TABLES, selected="", rows=[], columns=[],
                               query=sql, result=rows, result_columns=columns, error=None)
    except sqlite3.Error as e:
        return render_template("dashboard.html", tables=TABLES, selected="", rows=[], columns=[],
                               query=sql, result=None, result_columns=[], error=str(e))

@app.route("/clear")
@login_required
def clear_view():
    return redirect(url_for("dashboard"))

@app.route("/health")
def health():
    return {"status":"ok","database":os.path.basename(DB_PATH)}

if __name__ == "__main__":
    init_db()
    app.run(host="127.0.0.1", port=5000, debug=True)
