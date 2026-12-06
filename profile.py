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
from werkzeug.security import check_password_hash

from db import get_conn
from security import hash_password

profile_bp = Blueprint("profile", __name__, url_prefix="/profile")


def _require_reader():
    if current_user.role_code != "reader" or not current_user.reader_id:
        abort(403)


@profile_bp.route("/", methods=["GET", "POST"])
@login_required
def index():
    _require_reader()

    with get_conn() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT r.reader_id, r.name, r.gender, r.phone, r.dept,
                       r.status, rt.type_name, rt.max_borrow, rt.max_days
                FROM reader r
                JOIN reader_type rt ON r.type_id = rt.type_id
                WHERE r.reader_id = %s
                """,
                (current_user.reader_id,),
            )
            reader = cur.fetchone()

    if not reader:
        abort(404)

    if request.method == "POST":
        phone = request.form.get("phone", "").strip()
        dept = request.form.get("dept", "").strip()

        try:
            with get_conn() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        "UPDATE reader SET phone = %s, dept = %s "
                        "WHERE reader_id = %s",
                        (phone or None, dept or None, current_user.reader_id),
                    )
            flash("个人信息修改成功", "success")
            return redirect(url_for("profile.index"))
        except Exception as exc:
            flash(f"修改失败：{exc}", "error")

    return render_template("profile/index.html", reader=reader)


@profile_bp.route("/password", methods=["POST"])
@login_required
def change_password():
    _require_reader()

    old_password = request.form.get("old_password", "")
    new_password = request.form.get("new_password", "")
    confirm_password = request.form.get("confirm_password", "")

    if not old_password or not new_password:
        flash("原密码和新密码不能为空", "error")
        return redirect(url_for("profile.index"))

    if len(new_password) < 6:
        flash("新密码至少 6 位", "error")
        return redirect(url_for("profile.index"))

    if new_password != confirm_password:
        flash("两次输入的新密码不一致", "error")
        return redirect(url_for("profile.index"))

    with get_conn() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "SELECT password_hash FROM sys_user WHERE user_id = %s",
                (int(current_user.id),),
            )
            row = cur.fetchone()

            if not row or not check_password_hash(row["password_hash"], old_password):
                flash("原密码不正确", "error")
                return redirect(url_for("profile.index"))

            cur.execute(
                "UPDATE sys_user SET password_hash = %s WHERE user_id = %s",
                (hash_password(new_password), int(current_user.id)),
            )

    flash("密码修改成功，请重新登录", "success")
    return redirect(url_for("auth.logout"))
