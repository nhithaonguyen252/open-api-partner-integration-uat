"""
UAT - MOCK Open API (mo phong)
Chay: mo 1 terminal chay server (uvicorn app:app --reload), mo terminal thu 2 chay:  pytest -v
Test duoc viet theo TAI LIEU (docs/integration_guide.md). Test nao FAIL = server tra khac tai lieu -> ghi vao bug log.
"""
import os
import uuid
import requests

BASE = os.getenv("BASE_URL", "http://127.0.0.1:8000")
TOKEN = "demo-valid-token"
AUTH = {"Authorization": f"Bearer {TOKEN}"}


def new_ref():
    """Moi test dung partner_ref rieng de cac test khong anh huong nhau."""
    return "T-" + uuid.uuid4().hex[:10]


def body(**override):
    data = {"partner_ref": new_ref(), "from_account": "ACC001", "to_account": "ACC002",
            "amount": 1000, "currency": "VND", "description": "uat"}
    data.update(override)
    return data


def create(payload, headers=None):
    return requests.post(f"{BASE}/v1/transactions", json=payload, headers=AUTH if headers is None else headers, timeout=10)


def balance(acc):
    return requests.get(f"{BASE}/v1/accounts/{acc}/balance", headers=AUTH, timeout=10).json()["data"]["available_balance"]


def code(resp):
    return resp.json().get("error", {}).get("code")


# ---------- Nhom A: Tao giao dich ----------
def test_TC01_tao_giao_dich_thanh_cong():
    """Gui request dung -> 201, status SUCCESS, co transaction_id."""
    r = create(body())
    assert r.status_code == 201, r.text
    d = r.json()["data"]
    assert d["status"] == "SUCCESS" and d["transaction_id"].startswith("TXN")


def test_TC02_so_du_thay_doi_dung_sau_giao_dich():
    """Chuyen 1000: tai khoan nguon giam 1000, tai khoan nhan tang 1000."""
    a1, a2 = balance("ACC001"), balance("ACC002")
    assert create(body(amount=1000)).status_code == 201
    assert balance("ACC001") == a1 - 1000
    assert balance("ACC002") == a2 + 1000


def test_TC03_sai_token_tra_401():
    r = create(body(), headers={"Authorization": "Bearer sai-token"})
    assert r.status_code == 401 and code(r) == "E401_INVALID_TOKEN", r.text


def test_TC04_thieu_header_token_tra_401():
    r = create(body(), headers={})
    assert r.status_code == 401 and code(r) == "E401_INVALID_TOKEN", r.text


def test_TC05_thieu_truong_amount_tra_400_MISSING_FIELD():
    payload = body()
    del payload["amount"]
    r = create(payload)
    assert r.status_code == 400, r.text
    assert code(r) == "E400_MISSING_FIELD", f"Ma loi thuc te: {code(r)}"


def test_TC06_amount_bang_0_tra_400():
    r = create(body(amount=0))
    assert r.status_code == 400 and code(r) == "E400_INVALID_AMOUNT", r.text


def test_TC07_amount_am_tra_400():
    r = create(body(amount=-500))
    assert r.status_code == 400 and code(r) == "E400_INVALID_AMOUNT", r.text


def test_TC08_trung_partner_ref_tra_409():
    p = body()
    assert create(p).status_code == 201
    r = create(p)
    assert r.status_code == 409 and code(r) == "E409_DUPLICATE_REF", r.text


def test_TC09_khong_du_so_du_tra_422():
    r = create(body(from_account="ACC003", amount=500000))  # ACC003 chi co 100.000
    assert r.status_code == 422 and code(r) == "E422_INSUFFICIENT_FUNDS", r.text


def test_TC10_tai_khoan_nguon_khong_ton_tai_tra_404():
    r = create(body(from_account="ACC999"))
    assert r.status_code == 404 and code(r) == "E404_ACCOUNT_NOT_FOUND", r.text


def test_TC11_loai_tien_khac_VND_bi_tu_choi():
    r = create(body(currency="USD"))
    assert r.status_code == 400, f"Server tra {r.status_code}, mong doi 400"
    assert code(r) == "E400_UNSUPPORTED_CURRENCY"


def test_TC12_tai_khoan_nguon_trung_tai_khoan_nhan_bi_tu_choi():
    r = create(body(from_account="ACC001", to_account="ACC001"))
    assert r.status_code == 400, f"Server tra {r.status_code}, mong doi 400"
    assert code(r) == "E400_SAME_ACCOUNT"


def test_TC13_gia_lap_timeout_tra_504():
    r = create(body(), headers={**AUTH, "X-Simulate": "timeout"})
    assert r.status_code == 504 and code(r) == "E504_TIMEOUT", r.text


def test_TC14_gia_lap_pending_tra_202_PENDING():
    r = create(body(), headers={**AUTH, "X-Simulate": "pending"})
    assert r.json()["data"]["status"] == "PENDING"
    assert r.status_code == 202, f"Server tra {r.status_code}, tai lieu ghi 202"


def test_TC15_timeout_roi_gui_lai_cung_partner_ref():
    """Sau 504, gui lai cung partner_ref: giao dich chua duoc ghi nhan nen phai tao duoc (201)."""
    p = body()
    assert create(p, headers={**AUTH, "X-Simulate": "timeout"}).status_code == 504
    assert create(p).status_code == 201


# ---------- Nhom B: Kiem tra trang thai ----------
def test_TC16_tra_trang_thai_giao_dich_SUCCESS():
    txn_id = create(body()).json()["data"]["transaction_id"]
    r = requests.get(f"{BASE}/v1/transactions/{txn_id}", headers=AUTH, timeout=10)
    assert r.status_code == 200 and r.json()["data"]["status"] == "SUCCESS"


def test_TC17_tra_giao_dich_khong_ton_tai_tra_404():
    r = requests.get(f"{BASE}/v1/transactions/TXN999999", headers=AUTH, timeout=10)
    assert r.status_code == 404 and code(r) == "E404_TXN_NOT_FOUND", r.text


def test_TC18_giao_dich_pending_tra_ve_dung_trang_thai():
    txn_id = create(body(), headers={**AUTH, "X-Simulate": "pending"}).json()["data"]["transaction_id"]
    r = requests.get(f"{BASE}/v1/transactions/{txn_id}", headers=AUTH, timeout=10)
    assert r.status_code == 200 and r.json()["data"]["status"] == "PENDING"


# ---------- Nhom C: Xem so du ----------
def test_TC19_xem_so_du_thanh_cong():
    r = requests.get(f"{BASE}/v1/accounts/ACC001/balance", headers=AUTH, timeout=10)
    d = r.json()["data"]
    assert r.status_code == 200 and isinstance(d["available_balance"], int) and d["currency"] == "VND"


def test_TC20_xem_so_du_tai_khoan_khong_ton_tai_tra_404():
    r = requests.get(f"{BASE}/v1/accounts/ACC999/balance", headers=AUTH, timeout=10)
    assert r.status_code == 404 and code(r) == "E404_ACCOUNT_NOT_FOUND", r.text
