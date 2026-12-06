from flask import (
    Blueprint,
    abort,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from psycopg2.extras import RealDictCursor

from auth import role_required
from db import get_conn

readers_bp = Blueprint("readers", __name__, url_prefix="/readers")


def _reader_types():
    with get_conn() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "SELECT type_id, type_name, max_borrow, max_days "
                "FROM reader_type ORDER BY type_id"
            )
            return cur.fetchall()


@readers_bp.route("/")
@role_required("super_admin", "admin")
def list_readers():
    keyword = request.args.get("q", "").strip()
    type_id = request.args.get("type_id", "").strip()

    sql = """
        SELECT r.reader_id, r.name, r.gender, r.phone, r.dept,
               r.status, r.created_at, rt.type_name, rt.max_borrow,
               (SELECT COUNT(*) FROM borrow b
                WHERE b.reader_id = r.reader_id
                  AND b.return_date IS NULL) AS current_count
        FROM reader r
        JOIN reader_type rt ON r.type_id = rt.type_id
        WHERE 1 = 1
    """
    params = []

    if keyword:
        sql += " AND (r.reader_id LIKE %s OR r.name LIKE %s OR r.phone LIKE %s)"
        like = f"%{keyword}%"
        params.extend([like, like, like])

    if type_id.isdigit():
        sql += " AND r.type_id = %s"
        params.append(int(type_id))

    sql += " ORDER BY r.reader_id"

    with get_conn() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(sql, params)
            readers = cur.fetchall()

    return render_template(
        "readers/list.html",
        readers=readers,
        reader_types=_reader_types(),
        keyword=keyword,
        type_id=type_id,
    )


@readers_bp.route("/add", methods=["GET", "POST"])
@role_required("super_admin", "admin")
def add_reader():
    reader_types = _reader_types()

    if request.method == "POST":
        form = request.form
        reader_id = form.get("reader_id", "").strip()
        name = form.get("name", "").strip()
        gender = form.get("gender", "").strip()
        phone = form.get("phone", "").strip()
        dept = form.get("dept", "").strip()
        type_id = form.get("type_id", "").strip()
        status = form.get("status", "正常").strip()

        error = None
        if not reader_id or not name or not type_id:
            error = "借书证号、姓名和读者类别不能为空"
        elif gender not in ("", "男", "女"):
            error = "性别不合法"
        elif status not in ("正常", "挂失", "注销"):
            error = "读者状态不合法"

        if error:
            flash(error, "error")
            return render_template(
                "readers/form.html",
                reader_types=reader_types,
                reader=form,
                is_edit=False,
            ), 400

        try:
            with get_conn() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO reader
                          (reader_id, type_id, name, gender, phone, dept, status)
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                        """,
                        (
                            reader_id,
                            int(type_id),
                            name,
                            gender or None,
                            phone or None,
                            dept or None,
                            status,
                        ),
                    )
            flash("读者新增成功", "success")
            return redirect(url_for("readers.list_readers"))
        except Exception as exc:
            flash(f"新增失败：{exc}", "error")
            return render_template(
                "readers/form.html",
                reader_types=reader_types,
                reader=form,
                is_edit=False,
            ), 400

    return render_template(
        "readers/form.html",
        reader_types=reader_types,
        reader=None,
        is_edit=False,
    )


@readers_bp.route("/<reader_id>/edit", methods=["GET", "POST"])
@role_required("super_admin", "admin")
def edit_reader(reader_id):
    with get_conn() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SELECT * FROM reader WHERE reader_id = %s", (reader_id,))
            reader = cur.fetchone()

    if not reader:
        abort(404)

    reader_types = _reader_types()

    if request.method == "POST":
        form = request.form
        name = form.get("name", "").strip()
        gender = form.get("gender", "").strip()
        phone = form.get("phone", "").strip()
        dept = form.get("dept", "").strip()
        type_id = form.get("type_id", "").strip()
        status = form.get("status", "正常").strip()

        error = None
        if not name or not type_id:
            error = "姓名和读者类别不能为空"
        elif gender not in ("", "男", "女"):
            error = "性别不合法"
        elif status not in ("正常", "挂失", "注销"):
            error = "读者状态不合法"

        if error:
            flash(error, "error")
            return render_template(
                "readers/form.html",
                reader_types=reader_types,
                reader=form,
                is_edit=True,
                reader_id=reader_id,
            ), 400

        try:
            with get_conn() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        UPDATE reader
                        SET type_id = %s,
                            name = %s,
                            gender = %s,
                            phone = %s,
                            dept = %s,
                            status = %s
                        WHERE reader_id = %s
                        """,
                        (
                            int(type_id),
                            name,
                            gender or None,
                            phone or None,
                            dept or None,
                            status,
                            reader_id,
                        ),
                    )
            flash("读者修改成功", "success")
            return redirect(url_for("readers.list_readers"))
        except Exception as exc:
            flash(f"修改失败：{exc}", "error")
            return render_template(
                "readers/form.html",
                reader_types=reader_types,
                reader=form,
                is_edit=True,
                reader_id=reader_id,
            ), 400

    return render_template(
        "readers/form.html",
        reader_types=reader_types,
        reader=reader,
        is_edit=True,
        reader_id=reader_id,
    )


@readers_bp.route("/<reader_id>/delete", methods=["POST"])
@role_required("super_admin", "admin")
def delete_reader(reader_id):
    with get_conn() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "SELECT COUNT(*) AS cnt FROM borrow WHERE reader_id = %s",
                (reader_id,),
            )
            history = cur.fetchone()["cnt"]

            if history > 0:
                cur.execute(
                    "UPDATE reader SET status = '注销' WHERE reader_id = %s",
                    (reader_id,),
                )
                flash("该读者有借阅历史，已改为注销", "success")
            else:
                cur.execute("DELETE FROM reader WHERE reader_id = %s", (reader_id,))
                flash("读者已删除", "success")

    return redirect(url_for("readers.list_readers"))
