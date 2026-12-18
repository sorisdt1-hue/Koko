"""알 도둑: 레어 펫 타이쿤 — 거래소 백엔드 (독립 실행 / 클라우드 배포용).

Flask + 표준 라이브러리 sqlite3만 사용한다.
사용자 파일이나 외부 계정은 전혀 읽지 않는다.

실행 방법
- 로컬:       python app.py                (기본 http://0.0.0.0:5000)
- 운영(배포): gunicorn app:app --bind 0.0.0.0:$PORT

환경변수
- PORT          HTTP 포트 (기본 5000)
- DATA_DIR      market.db 를 저장할 폴더. 배포 시 영구 디스크 경로를 지정한다.
                (기본: 이 app.py 가 있는 폴더)
- CORS_ORIGINS  허용할 웹 오리진. 기본 '*' (쉼표로 여러 도메인 지정 가능)
"""
import os
import sqlite3
import time

from flask import Flask, jsonify, request

app = Flask(__name__)

# ── CORS 설정 (Capacitor 웹뷰/브라우저에서 거래소 API 호출 허용) ──
CORS_ORIGINS = os.environ.get("CORS_ORIGINS", "*").strip() or "*"


def _allowed_origins():
    return [o.strip() for o in CORS_ORIGINS.split(",") if o.strip()]


@app.before_request
def _cors_preflight():
    """브라우저/웹뷰의 CORS 사전 요청(OPTIONS)에 빈 204로 응답한다."""
    if request.method == "OPTIONS":
        return ("", 204)


@app.after_request
def _add_cors_headers(resp):
    origins = _allowed_origins()
    origin = request.headers.get("Origin")
    if "*" in origins:
        resp.headers["Access-Control-Allow-Origin"] = "*"
    elif origin and origin in origins:
        resp.headers["Access-Control-Allow-Origin"] = origin
        resp.headers.add("Vary", "Origin")
    resp.headers.setdefault("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
    resp.headers.setdefault("Access-Control-Allow-Headers", "Content-Type, X-User")
    resp.headers.setdefault("Access-Control-Max-Age", "86400")
    return resp

MIN_PRICE = 10
MAX_PRICE = 1_000_000_000
MAX_ACTIVE_PER_SELLER = 30
MAX_NAME_LEN = 20
DEFAULT_SELLER_NAME = "익명 도둑"

# 페이지(PETS)와 같은 26종 펫 id
PET_IDS = {
    "slime", "chick", "puppy", "bunny", "cat", "fox", "penguin", "sheep", "owl",
    "squirrel", "lizard", "deer", "toad", "dragon", "whale", "griffin", "unicorn",
    "gumiho", "phoenix", "turtle", "chimera", "egggod",
    "baekho", "girin", "nebula", "arcana",
}

# DB가 비어 있을 때 1회만 넣는 기본 NPC/상점 매물 (일반~전설, ★1~★2)
SEED_LISTINGS = [
    ("slime", 1, 180, "npc:shop", "금고 상점"),
    ("fox", 1, 900, "npc:shop", "금고 상점"),
    ("deer", 2, 5200, "npc:trader", "별빛 수집가"),
    ("dragon", 1, 42000, "npc:trader", "별빛 수집가"),
    ("unicorn", 2, 180000, "npc:vault", "금고 대장간"),
    ("baekho", 1, 950000, "npc:vault", "전설의 상인"),
]


def _data_dir():
    d = os.environ.get("DATA_DIR") or os.path.dirname(os.path.abspath(__file__))
    try:
        os.makedirs(d, exist_ok=True)
    except Exception:
        pass
    return d


def _db_path():
    return os.path.join(_data_dir(), "market.db")


def _connect():
    conn = sqlite3.connect(_db_path(), timeout=15, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout = 15000")
    return conn


def _init_db(conn):
    try:
        conn.execute("PRAGMA journal_mode = WAL")
    except Exception:
        pass
    try:
        conn.execute("PRAGMA synchronous = NORMAL")
    except Exception:
        pass
    conn.execute("BEGIN IMMEDIATE")
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS listings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                pet_id TEXT NOT NULL,
                tier INTEGER NOT NULL,
                price INTEGER NOT NULL,
                seller_id TEXT NOT NULL,
                seller_name TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'active',
                buyer_id TEXT,
                created_at INTEGER NOT NULL,
                sold_at INTEGER,
                claimed INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_listings_status ON listings(status)")
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_listings_seller ON listings(seller_id, status)"
        )
        cnt = conn.execute("SELECT COUNT(*) AS c FROM listings").fetchone()["c"]
        if cnt == 0:
            now_ms = int(time.time() * 1000)
            n = len(SEED_LISTINGS)
            for i, (pid, tier, price, sid, sname) in enumerate(SEED_LISTINGS):
                conn.execute(
                    "INSERT INTO listings (pet_id, tier, price, seller_id, seller_name, status, created_at)"
                    " VALUES (?, ?, ?, ?, ?, 'active', ?)",
                    (pid, tier, price, sid, sname, now_ms - (n - i) * 1000),
                )
        conn.execute("COMMIT")
    except Exception:
        try:
            conn.execute("ROLLBACK")
        except Exception:
            pass
        raise


def _open_db():
    conn = _connect()
    _init_db(conn)
    return conn


def _user():
    u = (request.headers.get("X-User") or "").strip()
    if not u or len(u) > 128:
        return None
    return u


def _clean_name(v):
    if not isinstance(v, str):
        return DEFAULT_SELLER_NAME
    s = "".join(ch for ch in v if ch >= " " and ch != "\x7f").strip()
    s = s[:MAX_NAME_LEN].strip()
    return s or DEFAULT_SELLER_NAME


def _row_public(row, include_mine_for=None):
    d = {
        "id": int(row["id"]),
        "pet_id": row["pet_id"],
        "tier": int(row["tier"]),
        "price": int(row["price"]),
        "seller_name": row["seller_name"],
    }
    if include_mine_for is not None:
        d["mine"] = (row["seller_id"] == include_mine_for)
    return d


def _fail(code, message, status=400):
    return jsonify(ok=False, code=code, message=message), status


@app.get("/api/health")
def api_health():
    """배포 후 상태 확인용 헬스 체크."""
    return jsonify(ok=True, service="steal-an-egg-market", time=int(time.time()))


@app.get("/")
def api_index():
    return jsonify(
        ok=True,
        service="알 도둑: 레어 펫 타이쿤 — 거래소 API",
        endpoints=[
            "/api/health",
            "/api/market",
            "/api/market/list",
            "/api/market/buy",
            "/api/market/cancel",
            "/api/market/my_sales",
            "/api/market/claim",
        ],
    )


@app.get("/api/load")
def api_load():
    """앱이 여는 순간 불려가는 결정론적 응답: 활성 매물만."""
    conn = _open_db()
    try:
        rows = conn.execute(
            "SELECT id, pet_id, tier, price, seller_name FROM listings"
            " WHERE status = 'active' ORDER BY id ASC"
        ).fetchall()
        return jsonify(ok=True, listings=[_row_public(r) for r in rows])
    finally:
        conn.close()


@app.get("/api/market")
def api_market():
    """최신 활성 매물 + 최근 거래 완료 10건 + 내 매물/판매 대금."""
    me = _user()
    conn = _open_db()
    try:
        rows = conn.execute(
            "SELECT id, pet_id, tier, price, seller_name, seller_id FROM listings"
            " WHERE status = 'active' ORDER BY id ASC"
        ).fetchall()
        listings = [_row_public(r, me) if me else _row_public(r) for r in rows]

        hist = conn.execute(
            "SELECT id, pet_id, tier, price, sold_at FROM listings"
            " WHERE status = 'sold' ORDER BY sold_at DESC, id DESC LIMIT 10"
        ).fetchall()
        history = [
            {
                "id": int(r["id"]),
                "pet_id": r["pet_id"],
                "tier": int(r["tier"]),
                "price": int(r["price"]),
                "sold_at": int(r["sold_at"]) if r["sold_at"] is not None else None,
            }
            for r in hist
        ]

        my_listings = []
        my_sales = []
        total = 0
        if me:
            for r in conn.execute(
                "SELECT id, pet_id, tier, price, seller_name, seller_id FROM listings"
                " WHERE seller_id = ? AND status = 'active' ORDER BY id DESC",
                (me,),
            ).fetchall():
                my_listings.append(_row_public(r, me))
            sales = conn.execute(
                "SELECT id, pet_id, tier, price, sold_at FROM listings"
                " WHERE seller_id = ? AND status = 'sold' AND claimed = 0"
                " ORDER BY sold_at ASC, id ASC",
                (me,),
            ).fetchall()
            for r in sales:
                total += int(r["price"])
                my_sales.append(
                    {
                        "id": int(r["id"]),
                        "pet_id": r["pet_id"],
                        "tier": int(r["tier"]),
                        "price": int(r["price"]),
                        "sold_at": int(r["sold_at"]) if r["sold_at"] is not None else None,
                    }
                )

        return jsonify(
            ok=True,
            listings=listings,
            history=history,
            my_listings=my_listings,
            my_sales=my_sales,
            my_sales_total=total,
        )
    finally:
        conn.close()


@app.post("/api/market/list")
def api_list():
    me = _user()
    if not me:
        return _fail("no_user", "판매자 정보를 확인할 수 없어요.", 401)
    body = request.get_json(silent=True) or {}
    pet_id = body.get("pet_id")
    if not isinstance(pet_id, str) or pet_id not in PET_IDS:
        return _fail("bad_pet", "알 수 없는 펫이에요.", 400)
    try:
        tier = int(body.get("tier"))
    except Exception:
        return _fail("bad_tier", "등급(★)은 1~4 사이여야 해요.", 400)
    if tier < 1 or tier > 4:
        return _fail("bad_tier", "등급(★)은 1~4 사이여야 해요.", 400)
    price_raw = body.get("price")
    try:
        if isinstance(price_raw, bool):
            raise ValueError
        price_f = float(price_raw)
        if not (price_f == price_f) or price_f != int(price_f):
            raise ValueError
        price = int(price_f)
    except Exception:
        return _fail("bad_price", "가격은 정수로 입력해 주세요.", 400)
    if price < MIN_PRICE or price > MAX_PRICE:
        return _fail(
            "bad_price",
            "가격은 " + format(MIN_PRICE, ",") + " ~ " + format(MAX_PRICE, ",") + " 코인 사이여야 해요.",
            400,
        )
    seller_name = _clean_name(body.get("seller_name"))

    conn = _open_db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        try:
            active_cnt = conn.execute(
                "SELECT COUNT(*) AS c FROM listings WHERE seller_id = ? AND status = 'active'",
                (me,),
            ).fetchone()["c"]
            if active_cnt >= MAX_ACTIVE_PER_SELLER:
                conn.execute("ROLLBACK")
                return _fail(
                    "too_many",
                    "동시 등록은 최대 " + str(MAX_ACTIVE_PER_SELLER) + "개까지 가능해요.",
                    400,
                )
            cur = conn.execute(
                "INSERT INTO listings (pet_id, tier, price, seller_id, seller_name, status, created_at)"
                " VALUES (?, ?, ?, ?, ?, 'active', ?)",
                (pet_id, tier, price, me, seller_name, int(time.time() * 1000)),
            )
            new_id = cur.lastrowid
            row = conn.execute(
                "SELECT id, pet_id, tier, price, seller_name, seller_id FROM listings WHERE id = ?",
                (new_id,),
            ).fetchone()
            conn.execute("COMMIT")
        except Exception:
            try:
                conn.execute("ROLLBACK")
            except Exception:
                pass
            raise
        return jsonify(ok=True, listing=_row_public(row, me))
    finally:
        conn.close()


@app.post("/api/market/buy")
def api_buy():
    me = _user()
    if not me:
        return _fail("no_user", "구매자 정보를 확인할 수 없어요.", 401)
    body = request.get_json(silent=True) or {}
    try:
        lid = int(body.get("listing_id"))
    except Exception:
        return _fail("bad_id", "매물 번호가 올바르지 않아요.", 400)

    conn = _open_db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        try:
            row = conn.execute("SELECT * FROM listings WHERE id = ?", (lid,)).fetchone()
            if row is None:
                conn.execute("ROLLBACK")
                return _fail("not_found", "존재하지 않는 매물이에요.", 404)
            if row["seller_id"] == me:
                conn.execute("ROLLBACK")
                return _fail("own_listing", "내 매물은 직접 살 수 없어요.", 400)
            if row["status"] == "sold":
                conn.execute("ROLLBACK")
                return _fail("already_sold", "이미 팔린 매물이에요.", 409)
            if row["status"] == "cancelled":
                conn.execute("ROLLBACK")
                return _fail("cancelled", "판매자가 등록을 취소한 매물이에요.", 409)
            cur = conn.execute(
                "UPDATE listings SET status = 'sold', buyer_id = ?, sold_at = ?, claimed = 0"
                " WHERE id = ? AND status = 'active'",
                (me, int(time.time() * 1000), lid),
            )
            if cur.rowcount != 1:
                conn.execute("ROLLBACK")
                return _fail("already_sold", "이미 팔린 매물이에요.", 409)
            row = conn.execute(
                "SELECT id, pet_id, tier, price, seller_name, seller_id FROM listings WHERE id = ?",
                (lid,),
            ).fetchone()
            conn.execute("COMMIT")
        except Exception:
            try:
                conn.execute("ROLLBACK")
            except Exception:
                pass
            raise
        return jsonify(ok=True, listing=_row_public(row, me))
    finally:
        conn.close()


@app.post("/api/market/cancel")
def api_cancel():
    me = _user()
    if not me:
        return _fail("no_user", "판매자 정보를 확인할 수 없어요.", 401)
    body = request.get_json(silent=True) or {}
    try:
        lid = int(body.get("listing_id"))
    except Exception:
        return _fail("bad_id", "매물 번호가 올바르지 않아요.", 400)

    conn = _open_db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        try:
            row = conn.execute("SELECT * FROM listings WHERE id = ?", (lid,)).fetchone()
            if row is None:
                conn.execute("ROLLBACK")
                return _fail("not_found", "존재하지 않는 매물이에요.", 404)
            if row["seller_id"] != me:
                conn.execute("ROLLBACK")
                return _fail("forbidden", "내가 등록한 매물만 취소할 수 있어요.", 403)
            if row["status"] == "sold":
                conn.execute("ROLLBACK")
                return _fail("already_sold", "이미 팔린 매물은 취소할 수 없어요.", 409)
            if row["status"] == "cancelled":
                conn.execute("ROLLBACK")
                return _fail("already_cancelled", "이미 취소된 매물이에요.", 409)
            cur = conn.execute(
                "UPDATE listings SET status = 'cancelled' WHERE id = ? AND status = 'active' AND seller_id = ?",
                (lid, me),
            )
            if cur.rowcount != 1:
                conn.execute("ROLLBACK")
                return _fail("already_sold", "이미 처리된 매물이에요.", 409)
            row = conn.execute(
                "SELECT id, pet_id, tier, price, seller_name, seller_id FROM listings WHERE id = ?",
                (lid,),
            ).fetchone()
            conn.execute("COMMIT")
        except Exception:
            try:
                conn.execute("ROLLBACK")
            except Exception:
                pass
            raise
        return jsonify(ok=True, listing=_row_public(row, me))
    finally:
        conn.close()


@app.get("/api/market/my_sales")
def api_my_sales():
    me = _user()
    if not me:
        return _fail("no_user", "판매자 정보를 확인할 수 없어요.", 401)
    conn = _open_db()
    try:
        rows = conn.execute(
            "SELECT id, pet_id, tier, price, sold_at FROM listings"
            " WHERE seller_id = ? AND status = 'sold' AND claimed = 0"
            " ORDER BY sold_at ASC, id ASC",
            (me,),
        ).fetchall()
        sales = [
            {
                "id": int(r["id"]),
                "pet_id": r["pet_id"],
                "tier": int(r["tier"]),
                "price": int(r["price"]),
                "sold_at": int(r["sold_at"]) if r["sold_at"] is not None else None,
            }
            for r in rows
        ]
        return jsonify(ok=True, my_sales=sales, my_sales_total=sum(s["price"] for s in sales))
    finally:
        conn.close()


@app.post("/api/market/claim")
def api_claim():
    me = _user()
    if not me:
        return _fail("no_user", "판매자 정보를 확인할 수 없어요.", 401)
    conn = _open_db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        try:
            rows = conn.execute(
                "SELECT id, pet_id, tier, price, sold_at FROM listings"
                " WHERE seller_id = ? AND status = 'sold' AND claimed = 0"
                " ORDER BY sold_at ASC, id ASC",
                (me,),
            ).fetchall()
            total = sum(int(r["price"]) for r in rows)
            if rows:
                conn.execute(
                    "UPDATE listings SET claimed = 1"
                    " WHERE seller_id = ? AND status = 'sold' AND claimed = 0",
                    (me,),
                )
            conn.execute("COMMIT")
        except Exception:
            try:
                conn.execute("ROLLBACK")
            except Exception:
                pass
            raise
        sales = [
            {
                "id": int(r["id"]),
                "pet_id": r["pet_id"],
                "tier": int(r["tier"]),
                "price": int(r["price"]),
                "sold_at": int(r["sold_at"]) if r["sold_at"] is not None else None,
            }
            for r in rows
        ]
        return jsonify(ok=True, total=total, count=len(sales), claimed_sales=sales)
    finally:
        conn.close()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, threaded=True)
