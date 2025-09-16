from flask import Flask, render_template, request, redirect, url_for, session, jsonify
import sqlite3

app = Flask(__name__)
app.secret_key = "secret123"  # required for session

# Database setup
def init_db():
    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  username TEXT UNIQUE,
                  password TEXT)''')
    conn.commit()
    conn.close()

init_db()
# Add after init_db()
def init_places_table():
    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS places
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  lat REAL,
                  lng REAL,
                  review TEXT,
                  added_by TEXT)''')
    conn.commit()
    conn.close()

init_places_table()

# Route to save new place
@app.route("/add_place", methods=["POST"])
def add_place():
    if "username" not in session:
        return jsonify({"status": "error", "message": "Login required"}), 403

    data = request.get_json(force=True)
    lat = data.get("lat")
    lng = data.get("lng")
    review = data.get("review", "")
    user = session["username"]

    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    c.execute("INSERT INTO places (lat, lng, review, added_by) VALUES (?, ?, ?, ?)",
              (lat, lng, review, user))
    place_id = c.lastrowid
    conn.commit()
    conn.close()

    return jsonify({"status": "success", "place": {"id": place_id, "lat": lat, "lng": lng, "review": review, "added_by": user}})


# Route to fetch all places
@app.route("/get_places", methods=["GET"])
def get_places():
    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    c.execute("SELECT id, lat, lng, review, added_by FROM places")
    rows = c.fetchall()
    conn.close()
    places = []
    for r in rows:
        places.append({"id": r[0], "lat": r[1], "lng": r[2], "review": r[3], "added_by": r[4]})
    return jsonify({"places": places})

@app.route("/delete_place", methods=["POST"])
def delete_place():
    if "username" not in session:
        return jsonify({"status": "error", "message": "Login required"}), 403

    data = request.get_json(force=True)
    place_id = data.get("id")
    if not place_id:
        return jsonify({"status": "error", "message": "Missing id"}), 400

    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    c.execute("SELECT added_by FROM places WHERE id=?", (place_id,))
    row = c.fetchone()
    if not row:
        conn.close()
        return jsonify({"status": "error", "message": "Not found"}), 404

    if row[0] != session["username"]:
        conn.close()
        return jsonify({"status": "error", "message": "Not allowed"}), 403

    c.execute("DELETE FROM places WHERE id=?", (place_id,))
    conn.commit()
    conn.close()
    return jsonify({"status": "success"})

@app.route("/dashboard")
def dashboard_page():
    if "username" not in session:
        return redirect(url_for("login"))
    return render_template("dashboard.html", username=session["username"])

@app.route("/my_reviews")
def my_reviews():
    if "username" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    c.execute("SELECT id, lat, lng, review FROM places WHERE added_by=?", (session["username"],))
    rows = c.fetchall()
    conn.close()

    return render_template("my_reviews.html", reviews=rows)


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = sqlite3.connect("database.db")
        c = conn.cursor()
        try:
            c.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, password))
            conn.commit()
        except:
            return "Username already exists!"
        conn.close()
        return redirect(url_for("login"))
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = sqlite3.connect("database.db")
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
        user = c.fetchone()
        conn.close()

        if user:
            session["username"] = username
            return redirect(url_for("dashboard_page"))

        else:
            return "Invalid credentials!"
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.pop("username", None)
    return redirect(url_for("index"))


# ✅ Protect map page
@app.route("/map")
def map_page():
    if "username" not in session:
        return redirect(url_for("login"))
    return render_template("map.html")

@app.route("/")
def index():
    # If user already logged in, skip welcome page → go to map
    if "username" in session:
        return redirect(url_for("map_page"))  # we'll define map_page below
    return render_template("index.html")

if __name__ == "__main__":
    app.run(debug=True)
