from werkzeug.security import generate_password_hash


def hash_password(password: str) -> str:
    """Generate a PBKDF2-SHA256 hash compatible with check_password_hash."""
    return generate_password_hash(password, method="pbkdf2:sha256:600000")
