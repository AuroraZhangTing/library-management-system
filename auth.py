from functools import wraps

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import (
    UserMixin,
    current_user,
    login_required,
    login_user,
    logout_user,
)
from psycopg2.extras import RealDictCursor
from werkzeug.security import check_password_hash

from db import get_conn
from extensions import login_manager
from security import hash_password

auth_bp = Blueprint("auth", __name__)


class User(UserMixin):
    def __init__(self, user_id, username, role_code, role_name, reader_id):
        self.id = str(user_id)
        self.username = username
        self.role_code = role_code
        self.role_name = role_name
        self.reader_id = reader_id

    def get_id(self):
        return self.id


def _load_user_row(user_id):
    with get_conn() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT u.user_id, u.username, u.reader_id, u.status,
                       r.role_code, r.role_name
                FROM sys_user u
                JOIN sys_role r ON u.role_id = r.role_id
                WHERE u.user_id = %s
                """,
                (user_id,),
            )
            return cur.fetchone()


@login_manager.user_loader
def load_user(user_id):
    row = _load_user_row(user_id)
    if not row or row["status"] != "正常":
        return None
    return User(
        row["user_id"],
        row["username"],
        row["role_code"],
        row["role_name"],
        row["reader_id"],
    )


def role_required(*role_codes):
    """Restrict a view to one or more role_code values."""
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapped(*args, **kwargs):
            if current_user.role_code not in role_codes:
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorator


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("index"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        with get_conn() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(
                    """
                    SELECT u.user_id, u.username, u.password_hash, u.reader_id,
                           u.status, r.role_code, r.role_name
                    FROM sys_user u
                    JOIN sys_role r ON u.role_id = r.role_id
                    WHERE u.username = %s
                    """,
                    (username,),
                )
                row = cur.fetchone()

        if not row or not check_password_hash(row["password_hash"], password):
            flash("用户名或密码错误", "error")
            return render_template("login.html"), 401

        if row["status"] != "正常":
            flash("该账号已被锁定或禁用，请联系管理员", "error")
            return render_template("login.html"), 403

        user = User(
            row["user_id"],
            row["username"],
            row["role_code"],
            row["role_name"],
            row["reader_id"],
        )
        login_user(user)
        flash(f"欢迎回来，{user.username}", "success")
        return redirect(url_for("index"))

    return render_template("login.html")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("index"))

    with get_conn() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "SELECT type_id, type_name, max_borrow, max_days "
                "FROM reader_type ORDER BY type_id"
            )
            reader_types = cur.fetchall()

    if request.method == "POST":
        form = request.form
        username = form.get("username", "").strip()
        password = form.get("password", "")
        confirm_password = form.get("confirm_password", "")
        reader_id = form.get("reader_id", "").strip()
        name = form.get("name", "").strip()
        gender = form.get("gender", "").strip()
        phone = form.get("phone", "").strip()
        dept = form.get("dept", "").strip()
        type_id = form.get("type_id", "").strip()

        error = None
        if not username or not password or not reader_id or not name or not type_id:
            error = "用户名、密码、借书证号、姓名和读者类别不能为空"
        elif len(username) < 3:
            error = "用户名至少 3 位"
        elif len(password) < 6:
            error = "密码至少 6 位"
        elif password != confirm_password:
            error = "两次输入的密码不一致"
        elif gender not in ("", "男", "女"):
            error = "性别不合法"
        elif not type_id.isdigit():
            error = "读者类别不合法"

        if error:
            flash(error, "error")
            return render_template(
                "register.html", reader_types=reader_types, form=form
            ), 400

        try:
            with get_conn() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cur:
                    cur.execute(
                        "SELECT role_id FROM sys_role WHERE role_code = 'reader'"
                    )
                    role = cur.fetchone()
                    if not role:
                        raise RuntimeError("读者角色不存在，请先执行课设2.sql")

                    cur.execute(
                        """
                        INSERT INTO reader
                          (reader_id, type_id, name, gender, phone, dept, status)
                        VALUES (%s, %s, %s, %s, %s, %s, '正常')
                        """,
                        (
                            reader_id,
                            int(type_id),
                            name,
                            gender or None,
                            phone or None,
                            dept or None,
                        ),
                    )

                    cur.execute(
                        """
                        INSERT INTO sys_user
                          (username, password_hash, role_id, reader_id, status)
                        VALUES (%s, %s, %s, %s, '正常')
                        """,
                        (
                            username,
                            hash_password(password),
                            role["role_id"],
                            reader_id,
                        ),
                    )
            flash("注册成功，请使用新账号登录", "success")
            return redirect(url_for("auth.login"))
        except Exception as exc:
            if getattr(exc, "pgcode", None) == "23505":
                flash("用户名或借书证号已被注册", "error")
            else:
                flash(f"注册失败：{exc}", "error")
            return render_template(
                "register.html", reader_types=reader_types, form=form
            ), 400

    return render_template("register.html", reader_types=reader_types, form=None)


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("已退出登录", "success")
    return redirect(url_for("auth.login"))
