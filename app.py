"""
MOCK Open API - Partner Integration (SIMULATED)
Du lieu va logic hoan toan gia lap, khong lien quan he thong cua bat ky ngan hang nao.
Chay:  uvicorn app:app --reload
Tai lieu tu dong (Swagger): http://127.0.0.1:8000/docs
"""
from datetime import datetime, timezone, timedelta
from itertools import count
from typing import Optional

from fastapi import FastAPI, Header, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel

app = FastAPI(title="MOCK Open API - Partner Integration (simulated)", version="0.1")

VALID_TOKEN = "demo-valid-token"
VN = timezone(timedelta(hours=7))

# "Co so du lieu" trong bo nho
ACCOUNTS = {"ACC001": 5_000_000, "ACC002": 1_000_000, "ACC003": 100_000}
TRANSACTIONS = {}      # transaction_id -> dict
PARTNER_REFS = set()   # de phat hien trung partner_ref
_seq = count(1)


def now():
    return datetime.now(VN).isoformat(timespec="seconds")


def error(status, code, message):
    return JSONResponse(status_code=status, content={
        "success": False, "error": {"code": code, "message": message}})


def check_token(authorization):
    return authorization == f"Bearer {VALID_TOKEN}"


class TransactionIn(BaseModel):
    partner_ref: str
    from_account: str
    to_account: str
    amount: int
    currency: str = "VND"
    description: Optional[str] = None


@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError):
    fields = ", ".join(str(e["loc"][-1]) for e in exc.errors())
    if any(e["type"] == "missing" for e in exc.errors()):
        return error(400, "E400_MISSING_FIELD", f"Thieu truong bat buoc: {fields}")
    return error(400, "E400_INVALID_REQUEST", f"Truong sai dinh dang: {fields}")


@app.post("/v1/transactions", status_code=201)
def create_transaction(body: TransactionIn,
                       response: Response,
                       authorization: Optional[str] = Header(None),
                       x_simulate: Optional[str] = Header(None)):
    """Tao giao dich. Header X-Simulate: timeout | pending de gia lap tinh huong."""
    if not check_token(authorization):
        return error(401, "E401_INVALID_TOKEN", "Token khong hop le hoac het han")
    if x_simulate == "timeout":
        return error(504, "E504_TIMEOUT", "He thong khong phan hoi, hay kiem tra lai trang thai giao dich")
    if body.amount <= 0:
        return error(400, "E400_INVALID_AMOUNT", "So tien phai lon hon 0")
    if body.currency != "VND":
        return error(400, "E400_UNSUPPORTED_CURRENCY", "Chi ho tro loai tien VND")
    if body.from_account == body.to_account:
        return error(400, "E400_SAME_ACCOUNT", "Tai khoan nguon trung tai khoan nhan")
    if body.from_account not in ACCOUNTS or body.to_account not in ACCOUNTS:
        return error(404, "E404_ACCOUNT_NOT_FOUND", "Khong tim thay tai khoan")
    if body.partner_ref in PARTNER_REFS:
        return error(409, "E409_DUPLICATE_REF", "partner_ref da duoc su dung")
    if ACCOUNTS[body.from_account] < body.amount:
        return error(422, "E422_INSUFFICIENT_FUNDS", "So du khong du")

    PARTNER_REFS.add(body.partner_ref)
    txn_id = f"TXN{next(_seq):04d}"
    status = "PENDING" if x_simulate == "pending" else "SUCCESS"
    if status == "PENDING":
        response.status_code = 202
    if status == "SUCCESS":
        ACCOUNTS[body.from_account] -= body.amount
        ACCOUNTS[body.to_account] += body.amount
    TRANSACTIONS[txn_id] = {"transaction_id": txn_id, "partner_ref": body.partner_ref,
                            "from_account": body.from_account, "to_account": body.to_account,
                            "amount": body.amount, "currency": body.currency,
                            "status": status, "created_at": now()}
    return {"success": True, "data": TRANSACTIONS[txn_id]}


@app.get("/v1/transactions/{transaction_id}")
def get_transaction(transaction_id: str, authorization: Optional[str] = Header(None)):
    if not check_token(authorization):
        return error(401, "E401_INVALID_TOKEN", "Token khong hop le hoac het han")
    txn = TRANSACTIONS.get(transaction_id)
    if not txn:
        return error(404, "E404_TXN_NOT_FOUND", "Khong tim thay giao dich")
    return {"success": True, "data": txn}


@app.get("/v1/accounts/{account_id}/balance")
def get_balance(account_id: str, authorization: Optional[str] = Header(None)):
    if not check_token(authorization):
        return error(401, "E401_INVALID_TOKEN", "Token khong hop le hoac het han")
    if account_id not in ACCOUNTS:
        return error(404, "E404_ACCOUNT_NOT_FOUND", "Khong tim thay tai khoan")
    return {"success": True, "data": {"account_id": account_id,
            "available_balance": ACCOUNTS[account_id], "currency": "VND", "as_of": now()}}
