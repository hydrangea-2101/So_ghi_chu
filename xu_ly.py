import bao_mat
import luu_tru

DO_DAI_MAT_KHAU_TOI_THIEU = 6
THONG_BAO_SAI_DANG_NHAP = "Sai ten nguoi dung hoac mat khau."

GhiChu = dict[str, int | str]
ThongTinNguoiDung = dict[str, int | str]


class LoiXacThuc(Exception):
    pass


class LoiKhongCoQuyen(Exception):
    pass


class LoiTrungDuLieu(Exception):
    pass


def _chuyen_doi_ds(rows: list[luu_tru.RowGhiChu]) -> list[GhiChu]:
    ket_qua: list[GhiChu] = []
    for row in rows:
        item: GhiChu = {
            "id": row[0],
            "tieu_de": row[1],
            "noi_dung": row[2],
            "phan_loai": row[3],
            "id_nguoi_dung": row[4],
        }
        ket_qua.append(item)
    return ket_qua


def lay_db_url() -> str:
    return luu_tru.lay_db_url()


def lay_secret_key() -> str:
    return bao_mat.lay_secret_key()


def khoi_tao(db_url: str) -> None:
    luu_tru.khoi_tao_db(db_url)


def dang_ky(
    db_url: str,
    ten_nguoi_dung: str,
    mat_khau: str,
) -> ThongTinNguoiDung:
    ten_sach = ten_nguoi_dung.strip()
    if not ten_sach:
        raise ValueError("Ten nguoi dung khong duoc de trong.")
    if not mat_khau.strip():
        raise ValueError("Mat khau khong duoc de trong.")
    if len(mat_khau) < DO_DAI_MAT_KHAU_TOI_THIEU:
        raise ValueError("Mat khau phai co it nhat 6 ky tu.")

    salt = bao_mat.tao_salt()
    mat_khau_bam = bao_mat.bam_mat_khau(mat_khau, salt)
    id_moi = luu_tru.them_nguoi_dung(
        ten_nguoi_dung=ten_sach,
        salt=salt,
        mat_khau_bam=mat_khau_bam,
        db_url=db_url,
    )
    if id_moi is None:
        raise LoiTrungDuLieu("Ten nguoi dung da ton tai.")

    return {"id": id_moi, "ten_nguoi_dung": ten_sach}


def dang_nhap(
    db_url: str,
    secret_key: str,
    ten_nguoi_dung: str,
    mat_khau: str,
    thoi_han_giay: int = bao_mat.THOI_HAN_TOKEN_MAC_DINH,
) -> ThongTinNguoiDung:
    ten_sach = ten_nguoi_dung.strip()
    if not ten_sach:
        raise ValueError("Ten nguoi dung khong duoc de trong.")
    if not mat_khau.strip():
        raise ValueError("Mat khau khong duoc de trong.")

    ho_so = luu_tru.tim_nguoi_dung_theo_ten(ten_sach, db_url)
    if ho_so is None:
        raise LoiXacThuc(THONG_BAO_SAI_DANG_NHAP)

    id_nd, ten_nd, salt, mat_khau_bam = ho_so
    if not bao_mat.kiem_tra_mat_khau(mat_khau, salt, mat_khau_bam):
        raise LoiXacThuc(THONG_BAO_SAI_DANG_NHAP)

    token = bao_mat.tao_token(
        id_nguoi_dung=id_nd,
        secret_key=secret_key,
        thoi_han_giay=thoi_han_giay,
    )
    return {"id": id_nd, "ten_nguoi_dung": ten_nd, "token": token}


def xac_thuc_header(authorization: str | None, secret_key: str) -> int:
    if authorization is None:
        raise LoiXacThuc("Thieu thong tin xac thuc.")
    tien_to = "Bearer "
    if not authorization.startswith(tien_to):
        raise LoiXacThuc("Dinh dang xac thuc khong hop le.")
    token = authorization[len(tien_to) :].strip()
    if not token:
        raise LoiXacThuc("Token khong hop le hoac da het han.")
    id_nguoi_dung = bao_mat.kiem_tra_token(token, secret_key)
    if id_nguoi_dung is None:
        raise LoiXacThuc("Token khong hop le hoac da het han.")
    return id_nguoi_dung


def them_ghi_chu(
    db_url: str,
    id_nguoi_dung: int,
    tieu_de: str,
    noi_dung: str,
    phan_loai: str = "",
) -> int:
    if id_nguoi_dung <= 0:
        raise ValueError("ID nguoi dung phai lon hon 0.")

    tieu_de_sach = tieu_de.strip()
    noi_dung_sach = noi_dung.strip()
    phan_loai_sach = phan_loai.strip()

    if not tieu_de_sach:
        raise ValueError("Tieu de khong duoc de trong.")
    if not noi_dung_sach:
        raise ValueError("Noi dung khong duoc de trong.")

    return luu_tru.them_ban_ghi(
        tieu_de=tieu_de_sach,
        noi_dung=noi_dung_sach,
        phan_loai=phan_loai_sach,
        id_nguoi_dung=id_nguoi_dung,
        db_url=db_url,
    )


def lay_danh_sach(db_url: str, id_nguoi_dung: int) -> list[GhiChu]:
    return _chuyen_doi_ds(
        luu_tru.lay_tat_ca_theo_nguoi_dung(id_nguoi_dung, db_url)
    )


def tim_kiem(
    db_url: str,
    id_nguoi_dung: int,
    tu_khoa: str,
) -> list[GhiChu]:
    tu_khoa_sach = tu_khoa.strip()
    if not tu_khoa_sach:
        raise ValueError("Tu khoa tim kiem khong duoc de trong.")
    return _chuyen_doi_ds(
        luu_tru.tim_theo_tu_khoa(id_nguoi_dung, tu_khoa_sach, db_url)
    )


def loc_theo_phan_loai(
    db_url: str,
    id_nguoi_dung: int,
    phan_loai: str,
) -> list[GhiChu]:
    phan_loai_sach = phan_loai.strip()
    if not phan_loai_sach:
        raise ValueError("Phan loai khong duoc de trong.")
    return _chuyen_doi_ds(
        luu_tru.loc_theo_nhan(id_nguoi_dung, phan_loai_sach, db_url)
    )


def sua_ghi_chu(
    db_url: str,
    id_nguoi_dung: int,
    id_ghi_chu: int,
    tieu_de: str,
    noi_dung: str,
    phan_loai: str = "",
) -> None:
    if id_ghi_chu <= 0:
        raise ValueError("ID ghi chu phai lon hon 0.")

    tieu_de_sach = tieu_de.strip()
    noi_dung_sach = noi_dung.strip()
    phan_loai_sach = phan_loai.strip()

    if not tieu_de_sach:
        raise ValueError("Tieu de khong duoc de trong.")
    if not noi_dung_sach:
        raise ValueError("Noi dung khong duoc de trong.")

    chu_so_huu_id = luu_tru.lay_chu_so_huu_ghi_chu(id_ghi_chu, db_url)
    if chu_so_huu_id is None:
        raise LookupError("Khong tim thay ghi chu.")
    if chu_so_huu_id != id_nguoi_dung:
        raise LoiKhongCoQuyen("Ban khong co quyen sua ghi chu nay.")

    da_sua = luu_tru.cap_nhat_ban_ghi(
        id_ghi_chu=id_ghi_chu,
        id_nguoi_dung=id_nguoi_dung,
        tieu_de=tieu_de_sach,
        noi_dung=noi_dung_sach,
        phan_loai=phan_loai_sach,
        db_url=db_url,
    )
    if not da_sua:
        raise LookupError("Khong tim thay ghi chu.")


def xoa_ghi_chu(
    db_url: str,
    id_nguoi_dung: int,
    id_ghi_chu: int,
) -> None:
    if id_ghi_chu <= 0:
        raise ValueError("ID ghi chu phai lon hon 0.")

    chu_so_huu_id = luu_tru.lay_chu_so_huu_ghi_chu(id_ghi_chu, db_url)
    if chu_so_huu_id is None:
        raise LookupError("Khong tim thay ghi chu.")
    if chu_so_huu_id != id_nguoi_dung:
        raise LoiKhongCoQuyen("Ban khong co quyen xoa ghi chu nay.")

    da_xoa = luu_tru.xoa_ban_ghi(
        id_ghi_chu=id_ghi_chu,
        id_nguoi_dung=id_nguoi_dung,
        db_url=db_url,
    )
    if not da_xoa:
        raise LookupError("Khong tim thay ghi chu.")
