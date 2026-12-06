from flask import (
    Blueprint,
    abort,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import current_user, login_required
from psycopg2.extras import RealDictCursor

from auth import role_required
from db import get_conn

borrow_bp = Blueprint("borrow", __name__, url_prefix="/borrow")


def _get_reader(reader_id):
    with get_conn() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT r.reader_id, r.name, r.gender, r.phone, r.dept, r.status,
                       rt.type_name, rt.max_borrow, rt.max_days
                FROM reader r
                JOIN reader_type rt ON r.type_id = rt.type_id
                WHERE r.reader_id = %s
                """,
                (reader_id,),
            )
            return cur.fetchone()


def _get_current_borrows(reader_id):
    with get_conn() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT b.borrow_id, b.book_id, bk.title, b.borrow_date,
                       b.due_date, b.status, b.overdue_days
                FROM borrow b
                JOIN book bk ON b.book_id = bk.book_id
                WHERE b.reader_id = %s
                  AND b.return_date IS NULL
                ORDER BY b.due_date
                """,
                (reader_id,),
            )
            return cur.fetchall()


def _get_available_books():
    with get_conn() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT book_id, title, stock
                FROM book
                WHERE status = '正常' AND stock > 0
                ORDER BY title
                """
            )
            return cur.fetchall()


def _reader_stats(reader_id):
    with get_conn() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT COUNT(*) AS current_count,
                       COALESCE(SUM(
                           CASE WHEN due_date < CURRENT_DATE THEN 1 ELSE 0 END
                       ), 0) AS overdue_count
                FROM borrow
                WHERE reader_id = %s
                  AND return_date IS NULL
                """,
                (reader_id,),
            )
            return cur.fetchone()


@borrow_bp.route("/")
@role_required("super_admin", "admin")
def borrow_index():
    reader_id = request.args.get("reader_id", "").strip()
    reader = None
    current_borrows = []
    stats = None

    if reader_id:
        reader = _get_reader(reader_id)
        if reader:
            current_borrows = _get_current_borrows(reader_id)
            stats = _reader_stats(reader_id)
        else:
            flash(f"读者 {reader_id} 不存在", "error")

    return render_template(
        "borrow/index.html",
        reader=reader,
        reader_id=reader_id,
        current_borrows=current_borrows,
        stats=stats,
        available_books=_get_available_books(),
    )


@borrow_bp.route("/borrow", methods=["POST"])
@role_required("super_admin", "admin")
def borrow_book():
    reader_id = request.form.get("reader_id", "").strip()
    book_id = request.form.get("book_id", "").strip()

    if not reader_id or not book_id:
        flash("请选择读者和图书", "error")
        return redirect(url_for("borrow.borrow_index", reader_id=reader_id))

    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("CALL sp_borrow_book(%s, %s)", (reader_id, book_id))
        flash("借书成功", "success")
    except Exception as exc:
        flash(f"借书失败：{exc}", "error")

    return redirect(url_for("borrow.borrow_index", reader_id=reader_id))


@borrow_bp.route("/return/<int:borrow_id>", methods=["POST"])
@role_required("super_admin", "admin")
def return_book(borrow_id):
    reader_id = request.form.get("reader_id", "").strip()

    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("CALL sp_return_book(%s)", (borrow_id,))
        flash("还书成功", "success")
    except Exception as exc:
        flash(f"还书失败：{exc}", "error")

    return redirect(url_for("borrow.borrow_index", reader_id=reader_id))


@borrow_bp.route("/my")
@login_required
def my_borrows():
    if current_user.role_code != "reader" or not current_user.reader_id:
        abort(403)

    with get_conn() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT b.borrow_id, b.book_id, bk.title, b.borrow_date,
                       b.due_date, b.return_date, b.status, b.overdue_days
                FROM borrow b
                JOIN book bk ON b.book_id = bk.book_id
                WHERE b.reader_id = %s
                ORDER BY b.borrow_date DESC, b.borrow_id DESC
                """,
                (current_user.reader_id,),
            )
            records = cur.fetchall()

    return render_template("borrow/my.html", records=records)
