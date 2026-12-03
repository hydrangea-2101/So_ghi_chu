import base64
import json
import os

import pytest

import bao_mat


def test_tao_salt_ngau_nhien() -> None:
    salt_1 = bao_mat.tao_salt()
    salt_2 = bao_mat.tao_salt()
    assert len(salt_1) == 32
    assert len(salt_2) == 32
    assert salt_1 != salt_2


def test_bam_mat_khau_cung_mat_khau_khac_salt_ra_khac_hash() -> None:
    salt_an = bao_mat.tao_salt()
    salt_binh = bao_mat.tao_salt()
    hash_an = bao_mat.bam_mat_khau("matkhau123", salt_an)
    hash_binh = bao_mat.bam_mat_khau("matkhau123", salt_binh)
    assert hash_an != hash_binh
    assert hash_an != "matkhau123"


def test_kiem_tra_mat_khau_dung_va_sai() -> None:
    salt = bao_mat.tao_salt()
    mat_khau_bam = bao_mat.bam_mat_khau("matkhau123", salt)
    assert bao_mat.kiem_tra_mat_khau("matkhau123", salt, mat_khau_bam) is True
    assert bao_mat.kiem_tra_mat_khau("sai_mat_khau", salt, mat_khau_bam) is False
    salt_moi = bao_mat.tao_salt()
    assert bao_mat.kiem_tra_mat_khau("matkhau123", salt_moi, mat_khau_bam) is False


def test_tao_va_kiem_tra_token_hop_le() -> None:
    token = bao_mat.tao_token(id_nguoi_dung=7, secret_key="khoa-bi-mat-test")
    assert bao_mat.kiem_tra_token(token, "khoa-bi-mat-test") == 7


def test_kiem_tra_token_bi_sua_user_id_bi_tu_choi() -> None:
    token = bao_mat.tao_token(id_nguoi_dung=2, secret_key="khoa-bi-mat-test")
    du_lieu_b64, chu_ky = token.split(".")
    du_lieu = json.loads(base64.urlsafe_b64decode(du_lieu_b64.encode("ascii")))
    du_lieu["user_id"] = 1
    du_lieu_gia_b64 = base64.urlsafe_b64encode(
        json.dumps(du_lieu).encode("utf-8")
    ).decode("ascii")
    token_gia = f"{du_lieu_gia_b64}.{chu_ky}"
    assert bao_mat.kiem_tra_token(token_gia, "khoa-bi-mat-test") is None


def test_kiem_tra_token_sai_khoa_va_sai_dinh_dang() -> None:
    token = bao_mat.tao_token(id_nguoi_dung=3, secret_key="khoa-dung")
    assert bao_mat.kiem_tra_token(token, "khoa-sai") is None
    assert bao_mat.kiem_tra_token("", "khoa-dung") is None
    assert bao_mat.kiem_tra_token("khong_co_dau_cham", "khoa-dung") is None
    assert bao_mat.kiem_tra_token("a.b.c", "khoa-dung") is None
    assert bao_mat.kiem_tra_token(".chi_co_chu_ky", "khoa-dung") is None


def test_kiem_tra_token_het_han_bi_tu_choi() -> None:
    token_het_han = bao_mat.tao_token(
        id_nguoi_dung=5,
        secret_key="khoa-bi-mat-test",
        thoi_han_giay=-1,
    )
    assert bao_mat.kiem_tra_token(token_het_han, "khoa-bi-mat-test") is None


def test_lay_secret_key_tu_bien_moi_truong() -> None:
    gia_tri_cu = os.environ.get("SECRET_KEY")
    try:
        os.environ["SECRET_KEY"] = "  khoa-tu-env  "
        assert bao_mat.lay_secret_key() == "khoa-tu-env"

        os.environ["SECRET_KEY"] = "   "
        with pytest.raises(RuntimeError):
            bao_mat.lay_secret_key()

        os.environ.pop("SECRET_KEY", None)
        with pytest.raises(RuntimeError):
            bao_mat.lay_secret_key()
    finally:
        if gia_tri_cu is None:
            os.environ.pop("SECRET_KEY", None)
        else:
            os.environ["SECRET_KEY"] = gia_tri_cu
