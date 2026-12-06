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


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("已退出登录", "success")
    return redirect(url_for("auth.login"))
