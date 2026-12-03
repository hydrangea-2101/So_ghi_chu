import os

import psycopg
import pytest

import xu_ly

SECRET_TEST = "khoa-bi-mat-dung-cho-pytest"


def chuan_bi_db_test() -> str:
    db_url = os.environ.get("TEST_DATABASE_URL", "").strip()
    if not db_url:
        raise RuntimeError("Chua cau hinh bien moi truong TEST_DATABASE_URL.")
    xu_ly.khoi_tao(db_url)
    with psycopg.connect(db_url) as conn:
        conn.execute("TRUNCATE TABLE ghi_chu, nguoi_dung RESTART IDENTITY")
    return db_url


def test_dang_ky_thanh_cong_va_chan_trung() -> None:
    db = chuan_bi_db_test()
    kq = xu_ly.dang_ky(db, "  an  ", "matkhau123")
    assert kq == {"id": 1, "ten_nguoi_dung": "an"}

    with pytest.raises(xu_ly.LoiTrungDuLieu):
        xu_ly.dang_ky(db, "an", "matkhaukhac")


def test_dang_ky_du_lieu_khong_hop_le() -> None:
    db = chuan_bi_db_test()
    with pytest.raises(ValueError, match="Ten nguoi dung"):
        xu_ly.dang_ky(db, "   ", "matkhau123")
    with pytest.raises(ValueError, match="Mat khau khong duoc de trong"):
        xu_ly.dang_ky(db, "an", "      ")
    with pytest.raises(ValueError, match="it nhat 6 ky tu"):
        xu_ly.dang_ky(db, "an", "12345")


def test_dang_nhap_thanh_cong_va_cung_thong_bao_khi_that_bai() -> None:
    db = chuan_bi_db_test()
    xu_ly.dang_ky(db, "an", "mat khau 123")

    kq = xu_ly.dang_nhap(db, SECRET_TEST, "  an  ", "mat khau 123")
    assert kq["id"] == 1
    assert kq["ten_nguoi_dung"] == "an"
    token = kq["token"]
    assert isinstance(token, str)
    assert xu_ly.xac_thuc_header(f"Bearer {token}", SECRET_TEST) == 1

    with pytest.raises(xu_ly.LoiXacThuc) as loi_khong_ton_tai:
        xu_ly.dang_nhap(db, SECRET_TEST, "khong_co", "mat khau 123")

    with pytest.raises(xu_ly.LoiXacThuc) as loi_sai_mat_khau:
        xu_ly.dang_nhap(db, SECRET_TEST, "an", "sai_roi")

    assert str(loi_khong_ton_tai.value) == xu_ly.THONG_BAO_SAI_DANG_NHAP
    assert str(loi_sai_mat_khau.value) == xu_ly.THONG_BAO_SAI_DANG_NHAP


def test_xac_thuc_header_cac_tinh_huong_loi() -> None:
    db = chuan_bi_db_test()
    xu_ly.dang_ky(db, "an", "matkhau123")
    kq_het_han = xu_ly.dang_nhap(
        db,
        SECRET_TEST,
        "an",
        "matkhau123",
        thoi_han_giay=-1,
    )
    token_het_han = kq_het_han["token"]
    assert isinstance(token_het_han, str)

    with pytest.raises(xu_ly.LoiXacThuc):
        xu_ly.xac_thuc_header(None, SECRET_TEST)
    with pytest.raises(xu_ly.LoiXacThuc):
        xu_ly.xac_thuc_header("Basic abc", SECRET_TEST)
    with pytest.raises(xu_ly.LoiXacThuc):
        xu_ly.xac_thuc_header("Bearer   ", SECRET_TEST)
    with pytest.raises(xu_ly.LoiXacThuc):
        xu_ly.xac_thuc_header("Bearer sai.token", SECRET_TEST)
    with pytest.raises(xu_ly.LoiXacThuc):
        xu_ly.xac_thuc_header(f"Bearer {token_het_han}", SECRET_TEST)


def test_co_lap_ghi_chu_va_phan_quyen_404_vs_403() -> None:
    db = chuan_bi_db_test()
    an = xu_ly.dang_ky(db, "an", "matkhau123")
    binh = xu_ly.dang_ky(db, "binh", "matkhau456")
    id_an = an["id"]
    id_binh = binh["id"]
    assert isinstance(id_an, int)
    assert isinstance(id_binh, int)

    id_gc_an = xu_ly.them_ghi_chu(db, id_an, "  Viec An  ", "  Bi mat  ", "  ca-nhan  ")
    id_gc_binh = xu_ly.them_ghi_chu(db, id_binh, "Viec Binh", "Di cho", "ca-nhan")

    assert xu_ly.lay_danh_sach(db, id_an) == [
        {
            "id": id_gc_an,
            "tieu_de": "Viec An",
            "noi_dung": "Bi mat",
            "phan_loai": "ca-nhan",
            "id_nguoi_dung": id_an,
        }
    ]
    assert xu_ly.tim_kiem(db, id_binh, "bi mat") == []
    assert xu_ly.loc_theo_phan_loai(db, id_binh, "ca-nhan") == [
        {
            "id": id_gc_binh,
            "tieu_de": "Viec Binh",
            "noi_dung": "Di cho",
            "phan_loai": "ca-nhan",
            "id_nguoi_dung": id_binh,
        }
    ]

    # Khong ton tai -> LookupError (404)
    with pytest.raises(LookupError):
        xu_ly.sua_ghi_chu(db, id_binh, 999, "Moi", "ND moi")
    with pytest.raises(LookupError):
        xu_ly.xoa_ghi_chu(db, id_binh, 999)

    # Ton tai nhung cua nguoi khac -> LoiKhongCoQuyen (403)
    with pytest.raises(xu_ly.LoiKhongCoQuyen):
        xu_ly.sua_ghi_chu(db, id_binh, id_gc_an, "Gia", "ND gia")
    with pytest.raises(xu_ly.LoiKhongCoQuyen):
        xu_ly.xoa_ghi_chu(db, id_binh, id_gc_an)

    # Chinh chu sua va xoa thanh cong
    xu_ly.sua_ghi_chu(db, id_an, id_gc_an, "Da sua", "ND da sua", "hoc-tap")
    assert xu_ly.lay_danh_sach(db, id_an)[0]["tieu_de"] == "Da sua"
    xu_ly.xoa_ghi_chu(db, id_an, id_gc_an)
    assert xu_ly.lay_danh_sach(db, id_an) == []


def test_loi_du_lieu_dau_vao_ghi_chu() -> None:
    db = chuan_bi_db_test()
    an = xu_ly.dang_ky(db, "an", "matkhau123")
    id_an = an["id"]
    assert isinstance(id_an, int)

    with pytest.raises(ValueError, match="Tieu de"):
        xu_ly.them_ghi_chu(db, id_an, "  ", "ND")
    with pytest.raises(ValueError, match="Noi dung"):
        xu_ly.them_ghi_chu(db, id_an, "TD", "  ")
    with pytest.raises(ValueError, match="Tu khoa"):
        xu_ly.tim_kiem(db, id_an, "  ")
    with pytest.raises(ValueError, match="Phan loai"):
        xu_ly.loc_theo_phan_loai(db, id_an, "  ")
    with pytest.raises(ValueError, match="ID ghi chu"):
        xu_ly.sua_ghi_chu(db, id_an, 0, "TD", "ND")
    with pytest.raises(ValueError, match="ID ghi chu"):
        xu_ly.xoa_ghi_chu(db, id_an, -1)
