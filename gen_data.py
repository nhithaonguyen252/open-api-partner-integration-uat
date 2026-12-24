"""
Sinh du lieu GIA cho buoc doi chieu (mo phong). Chay: python gen_data.py
Tao ra: data/bank_transactions.csv va data/partner_transactions.csv
Co chu y cai san mot so giao dich lech giua 2 ben de ban tim ra bang doi chieu.
"""
import random
from datetime import datetime, timedelta
import pandas as pd
import os

random.seed(42)
N = 300
os.makedirs("data", exist_ok=True)
start = datetime(2026, 12, 22, 8, 0, 0)

rows = []
for i in range(1, N + 1):
    t = start + timedelta(seconds=i * 90 + random.randint(0, 60))
    rows.append({
        "transaction_id": f"TXN{i:04d}",
        "partner_ref": f"P-20261222-{i:04d}",
        "amount": random.choice(range(20_000, 5_000_001, 10_000)),
        "currency": "VND",
        "status": random.choices(["SUCCESS", "FAILED"], weights=[92, 8])[0],
        "created_at": t.isoformat(sep=" "),
    })
bank = pd.DataFrame(rows)

partner = bank[["partner_ref", "amount", "status", "created_at"]].copy()
partner["created_at"] = (pd.to_datetime(partner["created_at"]) + pd.Timedelta(seconds=2)).dt.strftime("%Y-%m-%d %H:%M:%S")

success_idx = list(bank.index[bank["status"] == "SUCCESS"])
random.shuffle(success_idx)
take = lambda k: [success_idx.pop() for _ in range(k)]

# A: ngan hang co, doi tac khong co (4)
a = take(4)
# B: doi tac co, ngan hang khong co (5) - vd doi tac gui bi timeout, ngan hang chua tung nhan
b = take(5)
# C: lech so tien (3)
c = take(3)
# D: lech trang thai (6): 3 doi tac ghi FAILED, 3 doi tac ghi PENDING trong khi ngan hang SUCCESS
d = take(6)
# E: doi tac ghi trung 2 dong (2)
e = take(2)

for i in c:
    partner.loc[i, "amount"] = partner.loc[i, "amount"] + random.choice([10_000, -10_000, 100_000])
for k, i in enumerate(d):
    partner.loc[i, "status"] = "FAILED" if k < 3 else "PENDING"
partner.loc[b, "status"] = "PENDING"

partner_only_rows = partner.loc[b].copy()
bank_final = bank.drop(index=b)
partner_final = partner.drop(index=a)
partner_final = pd.concat([partner_final, partner.loc[e]], ignore_index=True)  # them dong trung
partner_final = partner_final.sort_values("created_at").reset_index(drop=True)

bank_final.to_csv("data/bank_transactions.csv", index=False)
partner_final.to_csv("data/partner_transactions.csv", index=False)
print("bank:", len(bank_final), "partner:", len(partner_final))
