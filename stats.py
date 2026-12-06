from flask import Blueprint, render_template
from psycopg2.extras import RealDictCursor

from auth import role_required
from db import get_conn

stats_bp = Blueprint("stats", __name__, url_prefix="/stats")


@stats_bp.route("/")
@role_required("super_admin", "admin")
def index():
    with get_conn() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "SELECT COUNT(*) AS title_count, "
                "COALESCE(SUM(stock), 0) AS available_count "
                "FROM book WHERE status = '正常'"
            )
            overview = cur.fetchone()

            cur.execute(
                "SELECT COUNT(*) AS active_count FROM borrow "
                "WHERE return_date IS NULL"
            )
            overview["active_count"] = cur.fetchone()["active_count"]

            cur.execute(
                "SELECT COUNT(*) AS overdue_count FROM borrow "
                "WHERE return_date IS NULL AND due_date < CURRENT_DATE"
            )
            overview["overdue_count"] = cur.fetchone()["overdue_count"]
            overview["total_count"] = (
                overview["available_count"] + overview["active_count"]
            )

            cur.execute(
                """
                SELECT c.category_name,
                       COUNT(b.book_id) AS title_count,
                       COALESCE(SUM(b.stock), 0) AS stock_count
                FROM category c
                LEFT JOIN book b ON c.category_id = b.category_id
                GROUP BY c.category_id, c.category_name
                ORDER BY title_count DESC, c.category_id
                """
            )
            categories = cur.fetchall()

            cur.execute(
                """
                SELECT bk.book_id, bk.title, bk.author,
                       COUNT(*) AS borrow_count
                FROM borrow b
                JOIN book bk ON b.book_id = bk.book_id
                GROUP BY bk.book_id, bk.title, bk.author
                ORDER BY borrow_count DESC, bk.title
                LIMIT 8
                """
            )
            top_books = cur.fetchall()

            cur.execute(
                """
                SELECT r.reader_id, r.name,
                       COUNT(*) AS borrow_count,
                       SUM(CASE WHEN b.return_date IS NULL THEN 1 ELSE 0 END)
                           AS current_count
                FROM borrow b
                JOIN reader r ON b.reader_id = r.reader_id
                GROUP BY r.reader_id, r.name
                ORDER BY borrow_count DESC, r.reader_id
                LIMIT 8
                """
            )
            reader_ranking = cur.fetchall()

            cur.execute(
                """
                SELECT r.reader_id, r.name, r.phone,
                       bk.title, b.due_date,
                       CURRENT_DATE - b.due_date AS overdue_days
                FROM borrow b
                JOIN reader r ON b.reader_id = r.reader_id
                JOIN book bk ON b.book_id = bk.book_id
                WHERE b.return_date IS NULL
                  AND b.due_date < CURRENT_DATE
                ORDER BY overdue_days DESC, r.reader_id
                """
            )
            overdue_list = cur.fetchall()

            cur.execute(
                """
                SELECT job_id, dbname, job_status, next_run_date, interval
                FROM pg_job
                WHERE job_id = 1001
                """
            )
            job = cur.fetchone()

    return render_template(
        "stats/index.html",
        overview=overview,
        categories=categories,
        top_books=top_books,
        reader_ranking=reader_ranking,
        overdue_list=overdue_list,
        job=job,
    )
