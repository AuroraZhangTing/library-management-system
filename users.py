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
from security import hash_password

users_bp = Blueprint("users", __name__, url_prefix="/users")


def _roles():
    with get_conn() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "SELECT role_id, role_code, role_name FROM sys_role ORDER BY role_id"
            )
            return cur.fetchall()


def _readers():
    with get_conn() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "SELECT reader_id, name, status FROM reader ORDER BY reader_id"
            )
            return cur.fetchall()


@users_bp.route("/")
@role_required("super_admin")
def list_users():
    with get_conn() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT u.user_id, u.username, u.status, u.created_at,
                       r.role_code, r.role_name,
                       u.reader_id, rd.name AS reader_name
                FROM sys_user u
                JOIN sys_role r ON u.role_id = r.role_id
                LEFT JOIN reader rd ON u.reader_id = rd.reader_id
                ORDER BY u.user_id
                """
            )
            users = cur.fetchall()

    return render_template("users/list.html", users=users)


@users_bp.route("/add", methods=["GET", "POST"])
@role_required("super_admin")
def add_user():
    roles = _roles()
    readers = _readers()

    if request.method == "POST":
        form = request.form
        username = form.get("username", "").strip()
        password = form.get("password", "")
        role_id = form.get("role_id", "").strip()
        reader_id = form.get("reader_id", "").strip()
        status = form.get("status", "正常").strip()

        error = None
        if not username or not password or not role_id:
            error = "用户名、密码和角色不能为空"
        elif len(password) < 6:
            error = "密码至少 6 位"
        elif status not in ("正常", "锁定", "禁用"):
            error = "用户状态不合法"

        role = next((r for r in roles if str(r["role_id"]) == role_id), None)
        if not error and role and role["role_code"] == "reader" and not reader_id:
            error = "读者角色必须关联一个读者"

        if error:
            flash(error, "error")
            return render_template(
                "users/form.html",
                roles=roles,
                readers=readers,
                user=form,
                is_edit=False,
            ), 400

        try:
            with get_conn() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO sys_user
                          (username, password_hash, role_id, reader_id, status)
                        VALUES (%s, %s, %s, %s, %s)
                        """,
                        (
                            username,
                            hash_password(password),
                            int(role_id),
                            reader_id or None,
                            status,
                        ),
                    )
            flash("用户新增成功", "success")
            return redirect(url_for("users.list_users"))
        except Exception as exc:
            flash(f"新增失败：{exc}", "error")
            return render_template(
                "users/form.html",
                roles=roles,
                readers=readers,
                user=form,
                is_edit=False,
            ), 400

    return render_template(
        "users/form.html",
        roles=roles,
        readers=readers,
        user=None,
        is_edit=False,
    )


@users_bp.route("/<int:user_id>/edit", methods=["GET", "POST"])
@role_required("super_admin")
def edit_user(user_id):
    with get_conn() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SELECT * FROM sys_user WHERE user_id = %s", (user_id,))
            user = cur.fetchone()

    if not user:
        abort(404)

    roles = _roles()
    readers = _readers()

    if request.method == "POST":
        form = request.form
        username = form.get("username", "").strip()
        password = form.get("password", "")
        role_id = form.get("role_id", "").strip()
        reader_id = form.get("reader_id", "").strip()
        status = form.get("status", "正常").strip()

        error = None
        if not username or not role_id:
            error = "用户名和角色不能为空"
        elif password and len(password) < 6:
            error = "新密码至少 6 位"
        elif status not in ("正常", "锁定", "禁用"):
            error = "用户状态不合法"

        role = next((r for r in roles if str(r["role_id"]) == role_id), None)
        if not error and role and role["role_code"] == "reader" and not reader_id:
            error = "读者角色必须关联一个读者"

        if error:
            flash(error, "error")
            return render_template(
                "users/form.html",
                roles=roles,
                readers=readers,
                user=form,
                is_edit=True,
                user_id=user_id,
            ), 400

        try:
            with get_conn() as conn:
                with conn.cursor() as cur:
                    if password:
                        cur.execute(
                            """
                            UPDATE sys_user
                            SET username = %s,
                                password_hash = %s,
                                role_id = %s,
                                reader_id = %s,
                                status = %s
                            WHERE user_id = %s
                            """,
                            (
                                username,
                                hash_password(password),
                                int(role_id),
                                reader_id or None,
                                status,
                                user_id,
                            ),
                        )
                    else:
                        cur.execute(
                            """
                            UPDATE sys_user
                            SET username = %s,
                                role_id = %s,
                                reader_id = %s,
                                status = %s
                            WHERE user_id = %s
                            """,
                            (
                                username,
                                int(role_id),
                                reader_id or None,
                                status,
                                user_id,
                            ),
                        )
            flash("用户修改成功", "success")
            return redirect(url_for("users.list_users"))
        except Exception as exc:
            flash(f"修改失败：{exc}", "error")
            return render_template(
                "users/form.html",
                roles=roles,
                readers=readers,
                user=form,
                is_edit=True,
                user_id=user_id,
            ), 400

    return render_template(
        "users/form.html",
        roles=roles,
        readers=readers,
        user=user,
        is_edit=True,
        user_id=user_id,
    )
