from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel

import luu_tru
import xu_ly


class DuLieuTaiKhoan(BaseModel):
    ten_nguoi_dung: str
    mat_khau: str


class DuLieuGhiChu(BaseModel):
    tieu_de: str
    noi_dung: str
    phan_loai: str = ""


def tao_ung_dung(
    db_url: str | None = None,
    secret_key: str | None = None,
) -> FastAPI:
    ket_noi = db_url
    if ket_noi is None:
        ket_noi = xu_ly.lay_db_url()

    khoa_bi_mat = secret_key
    if khoa_bi_mat is None:
        khoa_bi_mat = xu_ly.lay_secret_key()

    luu_tru.khoi_tao_db(ket_noi)
    ung_dung = FastAPI(title="So Ghi Chu API (Auth + PostgreSQL)")

    def lay_nguoi_dung_hien_tai(
        authorization: str | None = Header(default=None),
    ) -> int:
        try:
            return xu_ly.xac_thuc_header(authorization, khoa_bi_mat)
        except xu_ly.LoiXacThuc as err:
            raise HTTPException(status_code=401, detail=str(err)) from None

    @ung_dung.post("/dang-ky", status_code=201)
    def api_dang_ky(du_lieu: DuLieuTaiKhoan) -> xu_ly.ThongTinNguoiDung:
        try:
            return xu_ly.dang_ky(
                db_url=ket_noi,
                ten_nguoi_dung=du_lieu.ten_nguoi_dung,
                mat_khau=du_lieu.mat_khau,
            )
        except ValueError as err:
            raise HTTPException(status_code=400, detail=str(err)) from None
        except xu_ly.LoiTrungDuLieu as err:
            raise HTTPException(status_code=409, detail=str(err)) from None

    @ung_dung.post("/dang-nhap")
    def api_dang_nhap(du_lieu: DuLieuTaiKhoan) -> xu_ly.ThongTinNguoiDung:
        try:
            return xu_ly.dang_nhap(
                db_url=ket_noi,
                secret_key=khoa_bi_mat,
                ten_nguoi_dung=du_lieu.ten_nguoi_dung,
                mat_khau=du_lieu.mat_khau,
            )
        except ValueError as err:
            raise HTTPException(status_code=400, detail=str(err)) from None
        except xu_ly.LoiXacThuc as err:
            raise HTTPException(status_code=401, detail=str(err)) from None

    @ung_dung.get("/ghi-chu")
    def api_lay_danh_sach(
        tu_khoa: str | None = None,
        phan_loai: str | None = None,
        id_nguoi_dung: int = Depends(lay_nguoi_dung_hien_tai),
    ) -> list[xu_ly.GhiChu]:
        if tu_khoa is not None and phan_loai is not None:
            raise HTTPException(
                status_code=400,
                detail="Chi duoc dung tu_khoa hoac phan_loai, khong dung ca hai.",
            )
        try:
            if tu_khoa is not None:
                return xu_ly.tim_kiem(ket_noi, id_nguoi_dung, tu_khoa)
            if phan_loai is not None:
                return xu_ly.loc_theo_phan_loai(ket_noi, id_nguoi_dung, phan_loai)
            return xu_ly.lay_danh_sach(ket_noi, id_nguoi_dung)
        except ValueError as err:
            raise HTTPException(status_code=400, detail=str(err)) from None

    @ung_dung.post("/ghi-chu", status_code=201)
    def api_them_ghi_chu(
        du_lieu: DuLieuGhiChu,
        id_nguoi_dung: int = Depends(lay_nguoi_dung_hien_tai),
    ) -> dict[str, int]:
        try:
            id_moi = xu_ly.them_ghi_chu(
                db_url=ket_noi,
                id_nguoi_dung=id_nguoi_dung,
                tieu_de=du_lieu.tieu_de,
                noi_dung=du_lieu.noi_dung,
                phan_loai=du_lieu.phan_loai,
            )
            return {"id": id_moi}
        except ValueError as err:
            raise HTTPException(status_code=400, detail=str(err)) from None

    @ung_dung.put("/ghi-chu/{id_ghi_chu}")
    def api_sua_ghi_chu(
        id_ghi_chu: int,
        du_lieu: DuLieuGhiChu,
        id_nguoi_dung: int = Depends(lay_nguoi_dung_hien_tai),
    ) -> dict[str, int | str]:
        try:
            xu_ly.sua_ghi_chu(
                db_url=ket_noi,
                id_nguoi_dung=id_nguoi_dung,
                id_ghi_chu=id_ghi_chu,
                tieu_de=du_lieu.tieu_de,
                noi_dung=du_lieu.noi_dung,
                phan_loai=du_lieu.phan_loai,
            )
            return {"id": id_ghi_chu, "thong_bao": "Da cap nhat ghi chu."}
        except ValueError as err:
            raise HTTPException(status_code=400, detail=str(err)) from None
        except LookupError as err:
            raise HTTPException(status_code=404, detail=str(err)) from None
        except xu_ly.LoiKhongCoQuyen as err:
            raise HTTPException(status_code=403, detail=str(err)) from None

    @ung_dung.delete("/ghi-chu/{id_ghi_chu}")
    def api_xoa_ghi_chu(
        id_ghi_chu: int,
        id_nguoi_dung: int = Depends(lay_nguoi_dung_hien_tai),
    ) -> dict[str, int | str]:
        try:
            xu_ly.xoa_ghi_chu(
                db_url=ket_noi,
                id_nguoi_dung=id_nguoi_dung,
                id_ghi_chu=id_ghi_chu,
            )
            return {"id": id_ghi_chu, "thong_bao": "Da xoa ghi chu."}
        except ValueError as err:
            raise HTTPException(status_code=400, detail=str(err)) from None
        except LookupError as err:
            raise HTTPException(status_code=404, detail=str(err)) from None
        except xu_ly.LoiKhongCoQuyen as err:
            raise HTTPException(status_code=403, detail=str(err)) from None

    return ung_dung
