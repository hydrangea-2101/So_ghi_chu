import os

import psycopg
from fastapi.testclient import TestClient

import api
import bao_mat
import xu_ly

SECRET_TEST = "khoa-bi-mat-api-test"


def lay_test_db_url() -> str:
    db_url = os.environ.get("TEST_DATABASE_URL", "").strip()
    if not db_url:
        raise RuntimeError("Chua cau hinh bien moi truong TEST_DATABASE_URL.")
    return db_url


def tao_client_sach(raise_server_exceptions: bool = True) -> TestClient:
    db_url = lay_test_db_url()
    ung_dung = api.tao_ung_dung(db_url=db_url, secret_key=SECRET_TEST)
    with psycopg.connect(db_url) as conn:
        conn.execute("TRUNCATE TABLE ghi_chu, nguoi_dung RESTART IDENTITY")
    return TestClient(ung_dung, raise_server_exceptions=raise_server_exceptions)


def dang_ky_va_lay_header(
    client: TestClient,
    ten_nguoi_dung: str,
    mat_khau: str,
) -> dict[str, str]:
    res_dk = client.post(
        "/dang-ky",
        json={"ten_nguoi_dung": ten_nguoi_dung, "mat_khau": mat_khau},
    )
    assert res_dk.status_code == 201
    res_dn = client.post(
        "/dang-nhap",
        json={"ten_nguoi_dung": ten_nguoi_dung, "mat_khau": mat_khau},
    )
    assert res_dn.status_code == 200
    token = res_dn.json()["token"]
    return {"Authorization": f"Bearer {token}"}


def test_dang_ky_thanh_cong_va_loi_422_400_409() -> None:
    client = tao_client_sach()

    res_ok = client.post(
        "/dang-ky",
        json={"ten_nguoi_dung": "an", "mat_khau": "matkhau123"},
    )
    assert res_ok.status_code == 201
    body_ok = res_ok.json()
    assert body_ok == {"id": 1, "ten_nguoi_dung": "an"}
    assert "mat_khau" not in body_ok
    assert "salt" not in body_ok
    assert "mat_khau_bam" not in body_ok

    # Trung ten -> 409
    res_trung = client.post(
        "/dang-ky",
        json={"ten_nguoi_dung": "an", "mat_khau": "khac123456"},
    )
    assert res_trung.status_code == 409

    # Du lieu sai quy tac -> 400
    assert (
        client.post(
            "/dang-ky",
            json={"ten_nguoi_dung": "   ", "mat_khau": "matkhau123"},
        ).status_code
        == 400
    )
    assert (
        client.post(
            "/dang-ky",
            json={"ten_nguoi_dung": "binh", "mat_khau": "12345"},
        ).status_code
        == 400
    )

    # Thieu truong -> 422
    assert (
        client.post("/dang-ky", json={"ten_nguoi_dung": "binh"}).status_code == 422
    )


def test_dang_nhap_thanh_cong_va_an_thong_tin_401() -> None:
    client = tao_client_sach()
    client.post(
        "/dang-ky",
        json={"ten_nguoi_dung": "an", "mat_khau": "matkhau123"},
    )

    res_ok = client.post(
        "/dang-nhap",
        json={"ten_nguoi_dung": "an", "mat_khau": "matkhau123"},
    )
    assert res_ok.status_code == 200
    du_lieu = res_ok.json()
    assert du_lieu["id"] == 1
    assert du_lieu["ten_nguoi_dung"] == "an"
    assert isinstance(du_lieu["token"], str)

    # Khong ton tai tai khoan vs sai mat khau -> cung 401 va cung detail
    res_khong_co = client.post(
        "/dang-nhap",
        json={"ten_nguoi_dung": "khong_ton_tai", "mat_khau": "matkhau123"},
    )
    res_sai_mk = client.post(
        "/dang-nhap",
        json={"ten_nguoi_dung": "an", "mat_khau": "sai_mat_khau"},
    )
    assert res_khong_co.status_code == 401
    assert res_sai_mk.status_code == 401
    assert res_khong_co.json()["detail"] == xu_ly.THONG_BAO_SAI_DANG_NHAP
    assert res_sai_mk.json()["detail"] == xu_ly.THONG_BAO_SAI_DANG_NHAP

    # Rong -> 400, thieu truong -> 422
    assert (
        client.post(
            "/dang-nhap",
            json={"ten_nguoi_dung": " ", "mat_khau": "matkhau123"},
        ).status_code
        == 400
    )
    assert (
        client.post("/dang-nhap", json={"ten_nguoi_dung": "an"}).status_code == 422
    )


def test_cac_cong_ghi_chu_chan_401_khi_thieu_hoac_sai_token() -> None:
    client = tao_client_sach()
    token_het_han = bao_mat.tao_token(
        id_nguoi_dung=1,
        secret_key=SECRET_TEST,
        thoi_han_giay=-1,
    )

    assert client.get("/ghi-chu").status_code == 401
    assert (
        client.post(
            "/ghi-chu",
            json={"tieu_de": "TD", "noi_dung": "ND"},
        ).status_code
        == 401
    )
    assert (
        client.put(
            "/ghi-chu/1",
            json={"tieu_de": "TD", "noi_dung": "ND"},
            headers={"Authorization": "Basic abc"},
        ).status_code
        == 401
    )
    assert (
        client.delete(
            "/ghi-chu/1",
            headers={"Authorization": "Bearer gia.chu_ky"},
        ).status_code
        == 401
    )
    assert (
        client.get(
            "/ghi-chu",
            headers={"Authorization": f"Bearer {token_het_han}"},
        ).status_code
        == 401
    )


def test_co_lap_du_lieu_va_lay_id_tu_token_khong_tin_body() -> None:
    client = tao_client_sach()
    header_an = dang_ky_va_lay_header(client, "an", "matkhau123")
    header_binh = dang_ky_va_lay_header(client, "binh", "matkhau456")

    # An tao ghi chu
    res_an = client.post(
        "/ghi-chu",
        json={
            "tieu_de": "Ke hoach An",
            "noi_dung": "Tai lieu mat",
            "phan_loai": "cong-viec",
        },
        headers=header_an,
    )
    assert res_an.status_code == 201
    assert res_an.json() == {"id": 1}

    # Binh co tinh gui them id_nguoi_dung=1 trong Body -> van phai luu la cua Binh (2)
    res_binh = client.post(
        "/ghi-chu",
        json={
            "tieu_de": "Ghi chu Binh",
            "noi_dung": "Di cho",
            "phan_loai": "cong-viec",
            "id_nguoi_dung": 1,
        },
        headers=header_binh,
    )
    assert res_binh.status_code == 201
    assert res_binh.json() == {"id": 2}

    # GET /ghi-chu tra du 5 truong va chi tra cua chinh minh
    ds_an = client.get("/ghi-chu", headers=header_an)
    assert ds_an.status_code == 200
    assert ds_an.json() == [
        {
            "id": 1,
            "tieu_de": "Ke hoach An",
            "noi_dung": "Tai lieu mat",
            "phan_loai": "cong-viec",
            "id_nguoi_dung": 1,
        }
    ]

    ds_binh = client.get("/ghi-chu", headers=header_binh)
    assert ds_binh.status_code == 200
    assert ds_binh.json() == [
        {
            "id": 2,
            "tieu_de": "Ghi chu Binh",
            "noi_dung": "Di cho",
            "phan_loai": "cong-viec",
            "id_nguoi_dung": 2,
        }
    ]

    # Tim kiem va loc nhan van co lap hoan toan
    assert (
        client.get("/ghi-chu?tu_khoa=tai+lieu+mat", headers=header_binh).json()
        == []
    )
    assert (
        len(
            client.get(
                "/ghi-chu?phan_loai=cong-viec",
                headers=header_binh,
            ).json()
        )
        == 1
    )

    # Loi Query -> 400
    assert (
        client.get(
            "/ghi-chu?tu_khoa=a&phan_loai=b",
            headers=header_an,
        ).status_code
        == 400
    )


def test_phan_quyen_put_va_delete_404_403_400_200() -> None:
    client = tao_client_sach()
    header_an = dang_ky_va_lay_header(client, "an", "matkhau123")
    header_binh = dang_ky_va_lay_header(client, "binh", "matkhau456")

    res_tao = client.post(
        "/ghi-chu",
        json={"tieu_de": "Cu", "noi_dung": "ND cu", "phan_loai": "a"},
        headers=header_an,
    )
    id_gc = res_tao.json()["id"]

    # Khong ton tai -> 404
    assert (
        client.put(
            "/ghi-chu/999",
            json={"tieu_de": "Moi", "noi_dung": "ND moi"},
            headers=header_binh,
        ).status_code
        == 404
    )
    assert client.delete("/ghi-chu/999", headers=header_binh).status_code == 404

    # Cua nguoi khac -> 403
    assert (
        client.put(
            f"/ghi-chu/{id_gc}",
            json={"tieu_de": "Gia", "noi_dung": "ND gia"},
            headers=header_binh,
        ).status_code
        == 403
    )
    assert client.delete(f"/ghi-chu/{id_gc}", headers=header_binh).status_code == 403

    # ID <= 0 -> 400
    assert (
        client.put(
            "/ghi-chu/0",
            json={"tieu_de": "Moi", "noi_dung": "ND moi"},
            headers=header_an,
        ).status_code
        == 400
    )
    assert client.delete("/ghi-chu/0", headers=header_an).status_code == 400

    # Chinh chu sua va xoa -> 200
    res_sua = client.put(
        f"/ghi-chu/{id_gc}",
        json={"tieu_de": "Moi", "noi_dung": "ND moi", "phan_loai": "b"},
        headers=header_an,
    )
    assert res_sua.status_code == 200
    assert res_sua.json() == {"id": id_gc, "thong_bao": "Da cap nhat ghi chu."}

    res_xoa = client.delete(f"/ghi-chu/{id_gc}", headers=header_an)
    assert res_xoa.status_code == 200
    assert res_xoa.json() == {"id": id_gc, "thong_bao": "Da xoa ghi chu."}
    assert client.get("/ghi-chu", headers=header_an).json() == []


def test_loi_he_thong_500_khong_lo_chi_tiet_noi_bo() -> None:
    db_url = lay_test_db_url()
    client = tao_client_sach(raise_server_exceptions=False)
    header_an = dang_ky_va_lay_header(client, "an", "matkhau123")
    try:
        with psycopg.connect(db_url) as conn:
            conn.execute("DROP TABLE ghi_chu")
        res = client.get("/ghi-chu", headers=header_an)
        assert res.status_code == 500
        assert res.text == "Internal Server Error"
        assert "ghi_chu" not in res.text
        assert "psycopg" not in res.text
    finally:
        xu_ly.khoi_tao(db_url)
