import os

import psycopg

RowNguoiDung = tuple[int, str, str, str]
RowGhiChu = tuple[int, str, str, str, int]


def lay_db_url() -> str:
    db_url = os.environ.get("DATABASE_URL", "").strip()
    if not db_url:
        raise RuntimeError("Chua cau hinh bien moi truong DATABASE_URL.")
    return db_url


def khoi_tao_db(db_url: str) -> None:
    with psycopg.connect(db_url) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS nguoi_dung (
                id SERIAL PRIMARY KEY,
                ten_nguoi_dung TEXT NOT NULL UNIQUE,
                salt TEXT NOT NULL,
                mat_khau_bam TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS ghi_chu (
                id SERIAL PRIMARY KEY,
                tieu_de TEXT NOT NULL,
                noi_dung TEXT NOT NULL,
                phan_loai TEXT NOT NULL DEFAULT '',
                id_nguoi_dung INTEGER NOT NULL REFERENCES nguoi_dung(id)
            )
            """
        )


def them_nguoi_dung(
    ten_nguoi_dung: str,
    salt: str,
    mat_khau_bam: str,
    db_url: str,
) -> int | None:
    try:
        with psycopg.connect(db_url) as conn:
            row = conn.execute(
                """
                INSERT INTO nguoi_dung (ten_nguoi_dung, salt, mat_khau_bam)
                VALUES (%s, %s, %s)
                RETURNING id
                """,
                (ten_nguoi_dung, salt, mat_khau_bam),
            ).fetchone()
            if row is None:
                raise RuntimeError("Khong lay duoc id sau khi them nguoi dung.")
            id_moi: int = row[0]
            return id_moi
    except psycopg.errors.UniqueViolation:
        return None


def tim_nguoi_dung_theo_ten(
    ten_nguoi_dung: str,
    db_url: str,
) -> RowNguoiDung | None:
    with psycopg.connect(db_url) as conn:
        row: RowNguoiDung | None = conn.execute(
            """
            SELECT id, ten_nguoi_dung, salt, mat_khau_bam
            FROM nguoi_dung
            WHERE ten_nguoi_dung = %s
            """,
            (ten_nguoi_dung,),
        ).fetchone()
    return row


def them_ban_ghi(
    tieu_de: str,
    noi_dung: str,
    phan_loai: str,
    id_nguoi_dung: int,
    db_url: str,
) -> int:
    with psycopg.connect(db_url) as conn:
        row = conn.execute(
            """
            INSERT INTO ghi_chu (tieu_de, noi_dung, phan_loai, id_nguoi_dung)
            VALUES (%s, %s, %s, %s)
            RETURNING id
            """,
            (tieu_de, noi_dung, phan_loai, id_nguoi_dung),
        ).fetchone()
        if row is None:
            raise RuntimeError("Khong lay duoc id sau khi them ban ghi.")
        id_moi: int = row[0]
        return id_moi


def lay_tat_ca_theo_nguoi_dung(
    id_nguoi_dung: int,
    db_url: str,
) -> list[RowGhiChu]:
    with psycopg.connect(db_url) as conn:
        rows: list[RowGhiChu] = conn.execute(
            """
            SELECT id, tieu_de, noi_dung, phan_loai, id_nguoi_dung
            FROM ghi_chu
            WHERE id_nguoi_dung = %s
            ORDER BY id
            """,
            (id_nguoi_dung,),
        ).fetchall()
    return rows


def tim_theo_tu_khoa(
    id_nguoi_dung: int,
    tu_khoa: str,
    db_url: str,
) -> list[RowGhiChu]:
    mau = f"%{tu_khoa}%"
    with psycopg.connect(db_url) as conn:
        rows: list[RowGhiChu] = conn.execute(
            """
            SELECT id, tieu_de, noi_dung, phan_loai, id_nguoi_dung
            FROM ghi_chu
            WHERE id_nguoi_dung = %s AND (tieu_de ILIKE %s OR noi_dung ILIKE %s)
            ORDER BY id
            """,
            (id_nguoi_dung, mau, mau),
        ).fetchall()
    return rows


def loc_theo_nhan(
    id_nguoi_dung: int,
    phan_loai: str,
    db_url: str,
) -> list[RowGhiChu]:
    with psycopg.connect(db_url) as conn:
        rows: list[RowGhiChu] = conn.execute(
            """
            SELECT id, tieu_de, noi_dung, phan_loai, id_nguoi_dung
            FROM ghi_chu
            WHERE id_nguoi_dung = %s AND phan_loai = %s
            ORDER BY id
            """,
            (id_nguoi_dung, phan_loai),
        ).fetchall()
    return rows


def lay_chu_so_huu_ghi_chu(id_ghi_chu: int, db_url: str) -> int | None:
    with psycopg.connect(db_url) as conn:
        row = conn.execute(
            """
            SELECT id_nguoi_dung
            FROM ghi_chu
            WHERE id = %s
            """,
            (id_ghi_chu,),
        ).fetchone()
    if row is None:
        return None
    chu_so_huu_id: int = row[0]
    return chu_so_huu_id


def cap_nhat_ban_ghi(
    id_ghi_chu: int,
    id_nguoi_dung: int,
    tieu_de: str,
    noi_dung: str,
    phan_loai: str,
    db_url: str,
) -> bool:
    with psycopg.connect(db_url) as conn:
        cur = conn.execute(
            """
            UPDATE ghi_chu
            SET tieu_de = %s, noi_dung = %s, phan_loai = %s
            WHERE id = %s AND id_nguoi_dung = %s
            """,
            (tieu_de, noi_dung, phan_loai, id_ghi_chu, id_nguoi_dung),
        )
        return cur.rowcount > 0


def xoa_ban_ghi(
    id_ghi_chu: int,
    id_nguoi_dung: int,
    db_url: str,
) -> bool:
    with psycopg.connect(db_url) as conn:
        cur = conn.execute(
            "DELETE FROM ghi_chu WHERE id = %s AND id_nguoi_dung = %s",
            (id_ghi_chu, id_nguoi_dung),
        )
        return cur.rowcount > 0
