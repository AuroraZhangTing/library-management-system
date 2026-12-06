from datetime import date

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

books_bp = Blueprint("books", __name__, url_prefix="/books")


def _is_admin():
    return current_user.role_code in ("super_admin", "admin")


def _get_categories():
    with get_conn() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "SELECT category_id, category_name FROM category ORDER BY category_id"
            )
            return cur.fetchall()


@books_bp.route("/")
@login_required
def list_books():
    keyword = request.args.get("q", "").strip()
    category_id = request.args.get("category_id", "").strip()

    sql = """
        SELECT b.book_id, b.isbn, b.title, b.author, b.publisher,
               b.publish_date, b.price, b.stock, b.status,
               c.category_name
        FROM book b
        JOIN category c ON b.category_id = c.category_id
        WHERE 1 = 1
    """
    params = []

    if keyword:
        sql += " AND (b.title LIKE %s OR b.author LIKE %s OR b.isbn LIKE %s)"
        like = f"%{keyword}%"
        params.extend([like, like, like])

    if category_id.isdigit():
        sql += " AND b.category_id = %s"
        params.append(int(category_id))

    if not _is_admin():
        sql += " AND b.status = '正常'"

    sql += " ORDER BY b.book_id"

    with get_conn() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(sql, params)
            books = cur.fetchall()

    return render_template(
        "books/list.html",
        books=books,
        categories=_get_categories(),
        keyword=keyword,
        category_id=category_id,
        is_admin=_is_admin(),
    )


@books_bp.route("/add", methods=["GET", "POST"])
@role_required("super_admin", "admin")
def add_book():
    categories = _get_categories()

    if request.method == "POST":
        form = request.form
        book_id = form.get("book_id", "").strip()
        isbn = form.get("isbn", "").strip()
        title = form.get("title", "").strip()
        author = form.get("author", "").strip()
        publisher = form.get("publisher", "").strip()
        publish_date = form.get("publish_date", "").strip()
        category_id = form.get("category_id", "").strip()
        price = form.get("price", "0").strip()
        stock = form.get("stock", "0").strip()
        status = form.get("status", "正常").strip()

        error = None
        if not book_id or not isbn or not title or not category_id:
            error = "书号、ISBN、书名和分类不能为空"
        elif not price.replace(".", "", 1).isdigit():
            error = "价格必须是数字"
        elif not stock.isdigit():
            error = "库存必须是非负整数"
        elif status not in ("正常", "下架"):
            error = "图书状态不合法"

        if error:
            flash(error, "error")
            return render_template(
                "books/form.html",
                categories=categories,
                book=form,
                is_edit=False,
            ), 400

        try:
            with get_conn() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO book
                          (book_id, isbn, title, author, publisher, publish_date,
                           category_id, price, stock, status)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        """,
                        (
                            book_id,
                            isbn,
                            title,
                            author or None,
                            publisher or None,
                            publish_date or None,
                            int(category_id),
                            price,
                            int(stock),
                            status,
                        ),
                    )
            flash("图书新增成功", "success")
            return redirect(url_for("books.list_books"))
        except Exception as exc:
            flash(f"新增失败：{exc}", "error")
            return render_template(
                "books/form.html",
                categories=categories,
                book=form,
                is_edit=False,
            ), 400

    return render_template(
        "books/form.html",
        categories=categories,
        book=None,
        is_edit=False,
    )


@books_bp.route("/<book_id>/edit", methods=["GET", "POST"])
@role_required("super_admin", "admin")
def edit_book(book_id):
    with get_conn() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SELECT * FROM book WHERE book_id = %s", (book_id,))
            book = cur.fetchone()

    if not book:
        abort(404)

    categories = _get_categories()

    if request.method == "POST":
        form = request.form
        isbn = form.get("isbn", "").strip()
        title = form.get("title", "").strip()
        author = form.get("author", "").strip()
        publisher = form.get("publisher", "").strip()
        publish_date = form.get("publish_date", "").strip()
        category_id = form.get("category_id", "").strip()
        price = form.get("price", "0").strip()
        stock = form.get("stock", "0").strip()
        status = form.get("status", "正常").strip()

        error = None
        if not isbn or not title or not category_id:
            error = "ISBN、书名和分类不能为空"
        elif not price.replace(".", "", 1).isdigit():
            error = "价格必须是数字"
        elif not stock.isdigit():
            error = "库存必须是非负整数"
        elif status not in ("正常", "下架"):
            error = "图书状态不合法"

        if error:
            flash(error, "error")
            return render_template(
                "books/form.html",
                categories=categories,
                book=form,
                is_edit=True,
                book_id=book_id,
            ), 400

        try:
            with get_conn() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        UPDATE book
                        SET isbn = %s,
                            title = %s,
                            author = %s,
                            publisher = %s,
                            publish_date = %s,
                            category_id = %s,
                            price = %s,
                            stock = %s,
                            status = %s
                        WHERE book_id = %s
                        """,
                        (
                            isbn,
                            title,
                            author or None,
                            publisher or None,
                            publish_date or None,
                            int(category_id),
                            price,
                            int(stock),
                            status,
                            book_id,
                        ),
                    )
            flash("图书修改成功", "success")
            return redirect(url_for("books.list_books"))
        except Exception as exc:
            flash(f"修改失败：{exc}", "error")
            return render_template(
                "books/form.html",
                categories=categories,
                book=form,
                is_edit=True,
                book_id=book_id,
            ), 400

    return render_template(
        "books/form.html",
        categories=categories,
        book=book,
        is_edit=True,
        book_id=book_id,
    )


@books_bp.route("/<book_id>/delete", methods=["POST"])
@role_required("super_admin", "admin")
def delete_book(book_id):
    with get_conn() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "SELECT COUNT(*) AS cnt FROM borrow "
                "WHERE book_id = %s AND return_date IS NULL",
                (book_id,),
            )
            unreturned = cur.fetchone()["cnt"]

            if unreturned > 0:
                flash("该图书还有未归还记录，不能删除", "error")
                return redirect(url_for("books.list_books"))

            cur.execute(
                "SELECT COUNT(*) AS cnt FROM borrow WHERE book_id = %s",
                (book_id,),
            )
            history = cur.fetchone()["cnt"]

            if history == 0:
                cur.execute("DELETE FROM book WHERE book_id = %s", (book_id,))
                flash("图书已删除", "success")
            else:
                cur.execute(
                    "UPDATE book SET status = '下架' WHERE book_id = %s",
                    (book_id,),
                )
                flash("该图书有历史借阅记录，已改为下架", "success")

    return redirect(url_for("books.list_books"))
