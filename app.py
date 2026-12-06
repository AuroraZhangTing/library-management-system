import os

from flask import Flask, jsonify, render_template
from flask_login import login_required
from psycopg2.extras import RealDictCursor

from auth import auth_bp
from books import books_bp
from borrow import borrow_bp
from db import get_conn
from extensions import csrf, login_manager
from profile import profile_bp
from readers import readers_bp
from stats import stats_bp
from users import users_bp

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "dev-secret-key")
app.config["SECRET_KEY"] = app.secret_key

app.register_blueprint(auth_bp)
app.register_blueprint(books_bp)
app.register_blueprint(borrow_bp)
app.register_blueprint(stats_bp)
app.register_blueprint(readers_bp)
app.register_blueprint(users_bp)
app.register_blueprint(profile_bp)
csrf.init_app(app)
login_manager.init_app(app)
login_manager.login_view = "auth.login"
login_manager.login_message = "请先登录"
login_manager.login_message_category = "error"


@app.route("/")
@login_required
def index():
    with get_conn() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SELECT COUNT(*) AS book_count FROM book")
            book_count = cur.fetchone()["book_count"]

            cur.execute("SELECT COUNT(*) AS reader_count FROM reader")
            reader_count = cur.fetchone()["reader_count"]

            cur.execute(
                "SELECT COUNT(*) AS borrowing_count "
                "FROM borrow WHERE return_date IS NULL"
            )
            borrowing_count = cur.fetchone()["borrowing_count"]

            cur.execute(
                "SELECT COUNT(*) AS overdue_count "
                "FROM borrow "
                "WHERE return_date IS NULL AND due_date < CURRENT_DATE"
            )
            overdue_count = cur.fetchone()["overdue_count"]

    return render_template(
        "index.html",
        book_count=book_count,
        reader_count=reader_count,
        borrowing_count=borrowing_count,
        overdue_count=overdue_count,
    )


@app.route("/health")
def health():
    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
                cur.fetchone()
        return jsonify({"status": "ok", "database": "bookdb"})
    except Exception as exc:
        return jsonify({"status": "error", "message": str(exc)}), 500


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
