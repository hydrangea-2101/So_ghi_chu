import base64
import hashlib
import hmac
import json
import os
import secrets
import time

SO_VONG_BAM = 100_000
THOI_HAN_TOKEN_MAC_DINH = 3600


def lay_secret_key() -> str:
    secret_key = os.environ.get("SECRET_KEY", "").strip()
    if not secret_key:
        raise RuntimeError("Chua cau hinh bien moi truong SECRET_KEY.")
    return secret_key


def tao_salt() -> str:
    return secrets.token_hex(16)


def bam_mat_khau(mat_khau: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac(
        "sha256",
        mat_khau.encode("utf-8"),
        salt.encode("utf-8"),
        SO_VONG_BAM,
    ).hex()


def kiem_tra_mat_khau(mat_khau: str, salt: str, mat_khau_bam: str) -> bool:
    bam_lai = bam_mat_khau(mat_khau, salt)
    return hmac.compare_digest(bam_lai, mat_khau_bam)


def tao_token(
    id_nguoi_dung: int,
    secret_key: str,
    thoi_han_giay: int = THOI_HAN_TOKEN_MAC_DINH,
) -> str:
    du_lieu = {
        "user_id": id_nguoi_dung,
        "het_han": int(time.time()) + thoi_han_giay,
    }
    du_lieu_bytes = json.dumps(du_lieu).encode("utf-8")
    du_lieu_b64 = base64.urlsafe_b64encode(du_lieu_bytes).decode("ascii")
    chu_ky = hmac.new(
        secret_key.encode("utf-8"),
        du_lieu_b64.encode("ascii"),
        hashlib.sha256,
    ).hexdigest()
    return f"{du_lieu_b64}.{chu_ky}"


def kiem_tra_token(token: str, secret_key: str) -> int | None:
    cac_phan = token.split(".")
    if len(cac_phan) != 2:
        return None
    du_lieu_b64, chu_ky_gui_len = cac_phan
    if not du_lieu_b64 or not chu_ky_gui_len:
        return None

    chu_ky_dung = hmac.new(
        secret_key.encode("utf-8"),
        du_lieu_b64.encode("ascii"),
        hashlib.sha256,
    ).hexdigest()
    if not hmac.compare_digest(chu_ky_gui_len, chu_ky_dung):
        return None

    try:
        du_lieu_bytes = base64.urlsafe_b64decode(du_lieu_b64.encode("ascii"))
        du_lieu = json.loads(du_lieu_bytes.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return None

    if not isinstance(du_lieu, dict):
        return None
    user_id = du_lieu.get("user_id")
    het_han = du_lieu.get("het_han")
    if not isinstance(user_id, int) or isinstance(user_id, bool) or user_id <= 0:
        return None
    if not isinstance(het_han, int) or isinstance(het_han, bool):
        return None
    if int(time.time()) >= het_han:
        return None
    return user_id
