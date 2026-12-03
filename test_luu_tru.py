import os

import psycopg
import pytest

import luu_tru


def chuan_bi_db_test() -> str:
    db_url = os.environ.get("TEST_DATABASE_URL", "").strip()
    if not db_url:
        raise RuntimeError("Chua cau hinh bien moi truong TEST_DATABASE_URL.")
    luu_tru.khoi_tao_db(db_url)
    with psycopg.connect(db_url) as conn:
        conn.execute("TRUNCATE TABLE ghi_chu, nguoi_dung RESTART IDENTITY")
    return db_url


def test_lay_db_url() -> None:
    gia_tri_cu = os.environ.get("DATABASE_URL")
    try:
        os.environ["DATABASE_URL"] = "  postgresql://u:p@localhost:5433/db  "
        assert luu_tru.lay_db_url() == "postgresql://u:p@localhost:5433/db"

        os.environ["DATABASE_URL"] = "   "
        with pytest.raises(RuntimeError, match="DATABASE_URL"):
            luu_tru.lay_db_url()

        os.environ.pop("DATABASE_URL", None)
        with pytest.raises(RuntimeError, match="DATABASE_URL"):
            luu_tru.lay_db_url()
    finally:
        if gia_tri_cu is None:
            os.environ.pop("DATABASE_URL", None)
        else:
            os.environ["DATABASE_URL"] = gia_tri_cu


def test_them_va_tim_nguoi_dung_va_chan_trung_unique() -> None:
    db = chuan_bi_db_test()
    id_an = luu_tru.them_nguoi_dung("an", "salt_an", "hash_an", db)
    assert id_an == 1

    id_trung = luu_tru.them_nguoi_dung("an", "salt_khac", "hash_khac", db)
    assert id_trung is None

    assert luu_tru.tim_nguoi_dung_theo_ten("an", db) == (
        1,
        "an",
        "salt_an",
        "hash_an",
    )
    assert luu_tru.tim_nguoi_dung_theo_ten("khong_ton_tai", db) is None


def test_khoa_ngoai_chan_ghi_chu_khong_co_nguoi_dung() -> None:
    db = chuan_bi_db_test()
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        luu_tru.them_ban_ghi("Tieu de", "Noi dung", "hoc-tap", 999, db)


def test_co_lap_du_lieu_giua_hai_nguoi_dung_khi_doc_tim_loc() -> None:
    db = chuan_bi_db_test()
    id_an = luu_tru.them_nguoi_dung("an", "s1", "h1", db)
    id_binh = luu_tru.them_nguoi_dung("binh", "s2", "h2", db)
    assert id_an == 1
    assert id_binh == 2

    luu_tru.them_ban_ghi("Ghi chu An", "Noi dung bi-mat cua An", "hoc-tap", id_an, db)
    luu_tru.them_ban_ghi("Ghi chu Binh", "Mua do an", "hoc-tap", id_binh, db)

    assert luu_tru.lay_tat_ca_theo_nguoi_dung(id_an, db) == [
        (1, "Ghi chu An", "Noi dung bi-mat cua An", "hoc-tap", 1)
    ]
    assert luu_tru.lay_tat_ca_theo_nguoi_dung(id_binh, db) == [
        (2, "Ghi chu Binh", "Mua do an", "hoc-tap", 2)
    ]

    # Kiem tra bay ngoac SQL AND (... OR ...): Binh tim tu khoa trong noi_dung cua An
    assert luu_tru.tim_theo_tu_khoa(id_binh, "BI-MAT", db) == []
    assert luu_tru.tim_theo_tu_khoa(id_an, "BI-MAT", db) == [
        (1, "Ghi chu An", "Noi dung bi-mat cua An", "hoc-tap", 1)
    ]

    assert luu_tru.loc_theo_nhan(id_an, "hoc-tap", db) == [
        (1, "Ghi chu An", "Noi dung bi-mat cua An", "hoc-tap", 1)
    ]
    assert luu_tru.loc_theo_nhan(id_binh, "hoc-tap", db) == [
        (2, "Ghi chu Binh", "Mua do an", "hoc-tap", 2)
    ]


def test_lay_chu_so_huu_sua_va_xoa_hai_lop() -> None:
    db = chuan_bi_db_test()
    id_an = luu_tru.them_nguoi_dung("an", "s1", "h1", db)
    id_binh = luu_tru.them_nguoi_dung("binh", "s2", "h2", db)
    assert id_an == 1
    assert id_binh == 2

    id_gc = luu_tru.them_ban_ghi("Cu", "ND cu", "a", id_an, db)
    assert luu_tru.lay_chu_so_huu_ghi_chu(id_gc, db) == id_an
    assert luu_tru.lay_chu_so_huu_ghi_chu(999, db) is None

    # Binh khong the cap nhat hay xoa ghi chu cua An
    assert luu_tru.cap_nhat_ban_ghi(id_gc, id_binh, "Gia", "ND gia", "b", db) is False
    assert luu_tru.xoa_ban_ghi(id_gc, id_binh, db) is False

    # An cap nhat va xoa thanh cong
    assert luu_tru.cap_nhat_ban_ghi(id_gc, id_an, "Moi", "ND moi", "c", db) is True
    assert luu_tru.lay_tat_ca_theo_nguoi_dung(id_an, db) == [
        (id_gc, "Moi", "ND moi", "c", id_an)
    ]
    assert luu_tru.xoa_ban_ghi(id_gc, id_an, db) is True
    assert luu_tru.lay_chu_so_huu_ghi_chu(id_gc, db) is None
