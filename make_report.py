"""
Tao bao cao tu dong: python make_report.py
Doc:  data/bank_transactions.csv, data/partner_transactions.csv, test_cases.xlsx, bug_log.xlsx
Tao:  report/bao_cao_trien_khai.html  (+ report/bao_cao_trien_khai.pdf neu may co Chrome/Edge)
      report/charts/*.png
Neu khong tu tao duoc PDF: mo file .html bang trinh duyet, bam Ctrl+P, chon "Save as PDF".
"""
import base64
import os
import shutil
import subprocess
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Rectangle

# ====== Ban chinh o day ======
AUTHOR = "Nguyễn Trần Thảo Nhi"
PARTNER = "Ví ABC (mô phỏng)"
REPORT_DATE = "22/12/2026"
# =============================

OUT = Path("report")
CH = OUT / "charts"
CH.mkdir(parents=True, exist_ok=True)

# ---------- Mau (bang mau da kiem tra bang validator) ----------
BLUE, ORANGE = "#257de0", "#f47230"
INK, INK2, GRID, GRAY, GRAY_L = "#191919", "#666666", "#e6e6e6", "#c9ced6", "#eef0f3"
plt.rcParams.update({
    "font.family": ["Inter", "Segoe UI", "Arial", "DejaVu Sans"],
    "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK,
    "text.color": INK, "axes.spines.top": False, "axes.spines.right": False,
    "figure.facecolor": "white", "axes.facecolor": "white", "font.size": 10,
})


def vn_int(x):
    return f"{x:,.0f}".replace(",", ".")


def vn_pct(x):
    return f"{x:.1f}".replace(".", ",") + "%"


# ---------- 1. Doc du lieu ----------
bank = pd.read_csv("data/bank_transactions.csv")
partner = pd.read_csv("data/partner_transactions.csv")
tc = pd.read_excel("test_cases.xlsx")
bugs = pd.read_excel("bug_log.xlsx").dropna(subset=["Mã lỗi"])

# ---------- 2. Doi chieu ----------
n_dup = int(partner["partner_ref"].duplicated().sum())
dup_amount = int(partner[partner["partner_ref"].duplicated()]["amount"].sum())
pd_ = partner.drop_duplicates("partner_ref", keep="first")
m = bank.merge(pd_, on="partner_ref", how="outer", suffixes=("_bank", "_partner"), indicator=True)


def phan_loai(r):
    if r["_merge"] == "left_only":
        return "g1"
    if r["_merge"] == "right_only":
        return "g2"
    if r["amount_bank"] != r["amount_partner"]:
        return "g3"
    if r["status_bank"] != r["status_partner"]:
        return "g4"
    return "ok"


m["loai"] = m.apply(phan_loai, axis=1)
total = len(m)
lech = m[m["loai"] != "ok"]
n_ok = total - len(lech)
g = {k: m[m["loai"] == k] for k in ["g1", "g2", "g3", "g4"]}
val = {
    "g1": int(g["g1"]["amount_bank"].sum()),
    "g2": int(g["g2"]["amount_partner"].sum()),
    "g3": int((g["g3"]["amount_partner"] - g["g3"]["amount_bank"]).abs().sum()),
    "g4": int(g["g4"]["amount_bank"].sum()),
}
g4_failed = g["g4"][g["g4"]["status_partner"] == "FAILED"]
g4_pending = g["g4"][g["g4"]["status_partner"] == "PENDING"]

# ---------- 3. UAT ----------
n_tc = len(tc)
n_pass = int((tc["Đạt / Không đạt"] == "Đạt").sum())
n_fail = n_tc - n_pass
RETEST_COL = "Kết quả retest"
retest_done = RETEST_COL in tc.columns and bool((tc[RETEST_COL] == "Đạt").all())
sev_counts = bugs["Mức độ"].value_counts()
sev_text = " · ".join(f"{sev_counts[s]} {s}" for s in ["Nghiêm trọng", "Cao", "Trung bình", "Thấp"] if s in sev_counts)
high_bugs = bugs[bugs["Mức độ"].isin(["Cao", "Nghiêm trọng"])]


open_bugs = int((~bugs["Trạng thái"].isin(["Đã đóng"])).sum())
closed_bugs = len(bugs) - open_bugs
retest_text = f" Sau khi sửa lỗi, chạy lại toàn bộ bộ test (retest): {n_tc}/{n_tc} đạt, {closed_bugs}/{len(bugs)} lỗi đã đóng." if retest_done else ""

# ---------- 4. Bieu do ----------
def save(fig, name):
    fig.savefig(CH / name, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# 4.1 UAT theo nhom: xam = dat, cam = khong dat (emphasis)
order = list(dict.fromkeys(tc["Nhóm"]))
rows = []
for nhom in order:
    sub = tc[tc["Nhóm"] == nhom]
    rows.append((nhom, int((sub["Đạt / Không đạt"] == "Đạt").sum()), int((sub["Đạt / Không đạt"] != "Đạt").sum())))
rows.sort(key=lambda r: -(r[1] + r[2]))
fig, ax = plt.subplots(figsize=(7.2, 2.15))
y = np.arange(len(rows))[::-1]
for yi, (nhom, p, f) in zip(y, rows):
    ax.barh(yi, p, height=0.55, color=GRAY, edgecolor="white", linewidth=2)
    if f:
        ax.barh(yi, f, left=p, height=0.55, color=ORANGE, edgecolor="white", linewidth=2)
    ax.text(p / 2, yi, str(p), ha="center", va="center", color=INK, fontsize=9)
    if f:
        ax.text(p + f / 2, yi, str(f), ha="center", va="center", color=INK, fontsize=9, fontweight="bold")
ax.set_yticks(y)
ax.set_yticklabels([r[0] for r in rows])
ax.set_xlabel("Số test case")
ax.xaxis.grid(True, color=GRID, linewidth=0.8)
ax.set_axisbelow(True)
ax.set_xticks(range(0, max(r[1] + r[2] for r in rows) + 1))
ax.tick_params(axis="y", labelsize=9)
ax.tick_params(length=0)
for s in ["left", "bottom"]:
    ax.spines[s].set_visible(False)
ax.legend(handles=[Rectangle((0, 0), 1, 1, color=GRAY), Rectangle((0, 0), 1, 1, color=ORANGE)],
          labels=["Đạt", "Không đạt"], loc="lower right", frameon=False)
save(fig, "uat_theo_nhom.png")

# 4.2 Giao dich lech theo nhom: thanh ngang, mot mau, xep giam dan
labels = {"g1": "Ngân hàng có,\nđối tác không có", "g2": "Đối tác có,\nngân hàng không có",
          "g3": "Lệch số tiền", "g4": "Lệch trạng thái"}
items = [(labels[k], len(g[k])) for k in ["g1", "g2", "g3", "g4"]] + [("Đối tác ghi trùng\n(dòng thừa)", n_dup)]
items.sort(key=lambda t: -t[1])
fig, ax = plt.subplots(figsize=(7.2, 3.3))
y = np.arange(len(items))[::-1]
ax.barh(y, [i[1] for i in items], height=0.55, color=BLUE)
for yi, (_, v) in zip(y, items):
    ax.text(v + 0.12, yi, str(v), va="center", color=INK, fontsize=10, fontweight="bold")
ax.set_yticks(y)
ax.set_yticklabels([i[0] for i in items])
ax.set_xlabel("Số giao dịch")
ax.set_xlim(0, max(i[1] for i in items) + 1.2)
ax.xaxis.grid(True, color=GRID, linewidth=0.8)
ax.set_axisbelow(True)
ax.tick_params(length=0)
for s in ["left", "bottom"]:
    ax.spines[s].set_visible(False)
save(fig, "lech_theo_nhom.png")

# 4.3 Ma tran trang thai: o xam = khop, o xanh = lech (dam theo so luong)
rows_l = ["SUCCESS", "FAILED", "Không có"]
cols_l = ["SUCCESS", "FAILED", "PENDING", "Không có"]
mat = pd.DataFrame(0, index=rows_l, columns=cols_l)
for _, r in m.iterrows():
    if r["_merge"] == "left_only":
        mat.loc[r["status_bank"], "Không có"] += 1
    elif r["_merge"] == "right_only":
        mat.loc["Không có", r["status_partner"]] += 1
    else:
        mat.loc[r["status_bank"], r["status_partner"]] += 1
match_cells = {("SUCCESS", "SUCCESS"), ("FAILED", "FAILED")}
off = [mat.loc[r, c] for r in rows_l for c in cols_l if (r, c) not in match_cells and not (r == "Không có" and c == "Không có")]
vmax = max(off) if off else 1
ramp = ["#dbe9fb", "#9ec5f4", "#5a9fe9", "#257de0", "#1559a8"]
fig, ax = plt.subplots(figsize=(6.4, 3.3))
for i, r in enumerate(rows_l):
    for j, c in enumerate(cols_l):
        v = int(mat.loc[r, c])
        if r == "Không có" and c == "Không có":
            fc, txt, tcol = "white", "–", INK2
        elif (r, c) in match_cells:
            fc, txt, tcol = GRAY_L, str(v), INK2
        elif v == 0:
            fc, txt, tcol = "white", "0", "#9aa1ab"
        else:
            idx = min(len(ramp) - 1, int(round((v / vmax) * (len(ramp) - 1))))
            fc, txt, tcol = ramp[idx], str(v), ("white" if idx >= 3 else INK)
        ax.add_patch(Rectangle((j, len(rows_l) - 1 - i), 1, 1, facecolor=fc, edgecolor="white", linewidth=3))
        ax.text(j + 0.5, len(rows_l) - 1 - i + 0.5, txt, ha="center", va="center", color=tcol,
                fontsize=12, fontweight="bold" if tcol in ("white", INK) else "normal")
ax.set_xlim(0, len(cols_l))
ax.set_ylim(0, len(rows_l))
ax.set_xticks(np.arange(len(cols_l)) + 0.5)
ax.set_xticklabels(cols_l)
ax.set_yticks(np.arange(len(rows_l)) + 0.5)
ax.set_yticklabels(rows_l[::-1])
ax.xaxis.tick_top()
ax.xaxis.set_label_position("top")
ax.set_xlabel("Trạng thái phía đối tác")
ax.set_ylabel("Trạng thái phía ngân hàng")
ax.tick_params(length=0)
for s in ax.spines.values():
    s.set_visible(False)
save(fig, "ma_tran_trang_thai.png")


def b64(name):
    return base64.b64encode((CH / name).read_bytes()).decode()


# ---------- 5. HTML ----------
bug_rows = "".join(
    f"<tr><td><b>{r['Mã lỗi']}</b></td><td>{r['TC liên quan']}</td><td>{r['Tiêu đề']}</td>"
    f"<td><span class='badge'>{r['Mức độ']}</span></td><td>{r['Trạng thái']}</td></tr>"
    for _, r in bugs.iterrows())

group_rows = [
    ("Ngân hàng có, đối tác không có", len(g["g1"]), vn_int(val["g1"]) + " đ",
     "Đối tác không lưu bản ghi hoặc mất kết nối sau khi ngân hàng đã xử lý",
     "Khách bị trừ tiền nhưng đối tác không có đơn, dẫn đến khiếu nại, cần hoàn tiền",
     "Hai bên xác minh từng giao dịch; đối tác bổ sung đơn hoặc ngân hàng hoàn tiền", "Cao"),
    ("Đối tác có, ngân hàng không có", len(g["g2"]), vn_int(val["g2"]) + " đ",
     "Yêu cầu chưa tới ngân hàng (ví dụ timeout, mã 504); toàn bộ đang ở trạng thái PENDING",
     "Đơn bị treo, khách chưa mất tiền",
     "Gửi lại cùng partner_ref theo hướng dẫn hoặc hủy đơn", "Trung bình"),
    ("Lệch số tiền", len(g["g3"]), vn_int(val["g3"]) + " đ (chênh)",
     "Đối tác gửi hoặc ghi sai số tiền",
     "Thu thừa hoặc thiếu so với tiền thực chuyển",
     "Tra log request gốc, ngân hàng và đối tác cùng xác nhận số đúng", "Trung bình"),
    ("Lệch trạng thái", len(g["g4"]), vn_int(val["g4"]) + " đ",
     "Đối tác không cập nhật kết quả cuối (không tra trạng thái định kỳ)",
     f"{len(g4_failed)} giao dịch đối tác báo FAILED trong khi tiền đã chuyển: nguy cơ khách trả lại và bị trừ hai lần. "
     f"{len(g4_pending)} giao dịch PENDING: đơn bị treo",
     "Đối tác tra trạng thái định kỳ; cập nhật lại theo ngân hàng", "Cao"),
    ("Đối tác ghi trùng", n_dup, vn_int(dup_amount) + " đ (đếm thừa)",
     "Đối tác ghi hai dòng cho một giao dịch",
     "Báo cáo doanh thu của đối tác bị đếm thừa; ngân hàng chỉ có một giao dịch nên không bị trừ tiền hai lần",
     "Đối tác khử trùng theo partner_ref trước khi báo cáo", "Thấp"),
]
cause_rows = "".join(
    f"<tr><td><b>{a}</b></td><td class='num'>{b}</td><td class='num'>{c}</td><td>{d}</td><td>{e}</td><td>{f}</td>"
    f"<td><span class='badge'>{p}</span></td></tr>" for a, b, c, d, e, f, p in group_rows)

progress = [
    ("1. Tiếp nhận yêu cầu", "Hoàn thành", "Ghi nhận yêu cầu tích hợp của đối tác và chuyển nhân sự phụ trách"),
    ("2. Chuẩn bị", "Hoàn thành", "Gửi hướng dẫn tích hợp; cấp thông tin sandbox (URL, token, tài khoản test)"),
    ("3. Tích hợp và UAT", "Hoàn thành" if open_bugs == 0 else "Còn lỗi mở", f"Lần chạy đầu {n_pass}/{n_tc} đạt; {open_bugs} lỗi chưa đóng" + (f"; retest {n_tc}/{n_tc} đạt" if retest_done else "")),
    ("4. Đối chiếu và nghiệm thu", "Chưa nghiệm thu" if len(lech) else "Hoàn thành", f"{len(lech)} giao dịch lệch chưa xử lý xong; cần hai bên xác nhận"),
    ("5. Go-live và bàn giao", "Chưa thực hiện", "Chờ xử lý lỗi UAT và các giao dịch lệch"),
]
progress_rows = "".join(f"<tr><td><b>{a}</b></td><td><span class='badge'>{b}</span></td><td>{c}</td></tr>" for a, b, c in progress)

rec1 = ("<li><b>Duy trì bộ test:</b> các lỗi UAT đã được sửa và retest đạt toàn bộ; nên chạy lại bộ test mỗi khi API thay đổi để phát hiện lỗi quay lại (regression).</li>"
        if retest_done else
        "<li><b>Sửa lỗi trước go-live:</b> xử lý các lỗi UAT đã ghi nhận, ưu tiên lỗi mức Cao, rồi chạy lại toàn bộ bộ test để xác nhận.</li>")
high_text = "; ".join(f"{r['Mã lỗi']} ({r['Tiêu đề'][0].lower() + r['Tiêu đề'][1:]})" for _, r in high_bugs.iterrows()) or "không có"

html = f"""<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8">
<title>Báo cáo triển khai tích hợp đối tác - {PARTNER}</title>
<style>
@page {{ size: A4; margin: 10mm 13mm 10mm 13mm; }}
* {{ box-sizing: border-box; }}
body {{ font-family: Inter, "Segoe UI", Arial, sans-serif; color:{INK}; font-size:10pt; line-height:1.45; margin:0; -webkit-print-color-adjust:exact; print-color-adjust:exact; }}
.hero {{ background:#0f2f4f; color:white; padding:16px 22px; border-radius:10px; }}
.hero h1 {{ margin:0 0 4px; font-size:20pt; letter-spacing:-0.3px; }}
.hero .sub {{ color:#bcd3ea; font-size:10pt; }}
.note {{ margin:10px 0 0; padding:8px 12px; background:#fff6ee; border-left:3px solid {ORANGE}; font-size:9pt; color:#5a3a20; border-radius:4px; }}
h2 {{ font-size:13.5pt; margin:16px 0 8px; padding-bottom:4px; border-bottom:2px solid #0f2f4f; letter-spacing:-0.2px; }}
h3 {{ font-size:10.5pt; margin:14px 0 4px; color:{INK}; }}
.kpis {{ display:grid; grid-template-columns:repeat(4,1fr); gap:10px; margin:10px 0; }}
.kpi {{ border:1px solid {GRID}; border-radius:8px; padding:10px 12px; background:#fafbfc; }}
.kpi .v {{ font-size:22pt; font-weight:700; letter-spacing:-0.5px; line-height:1.1; }}
.kpi .l {{ font-size:8.6pt; color:{INK2}; margin-top:4px; }}
ul, ol {{ margin:4px 0 4px 18px; padding:0; }} li {{ margin:3px 0; }}
table {{ width:100%; border-collapse:collapse; font-size:8.8pt; margin:6px 0 10px; }}
th {{ background:#eef2f7; text-align:left; padding:6px 7px; border-bottom:1px solid #cfd6df; font-weight:600; }}
td {{ padding:6px 7px; border-bottom:1px solid {GRID}; vertical-align:top; }}
td.num {{ white-space:nowrap; text-align:right; }}
table.cause td:first-child {{ word-break:normal; }}
.badge {{ display:inline-block; padding:1px 8px; border:1px solid #b9c2cf; border-radius:999px; font-size:8pt; white-space:nowrap; }}
figure {{ margin:8px 0; }} figure img {{ width:100%; display:block; }}
figcaption {{ font-size:8.4pt; color:{INK2}; margin-top:2px; }}
.cols {{ display:grid; grid-template-columns:1.05fr 1fr; gap:14px; align-items:start; }}
.pb {{ page-break-before:always; }}
.foot {{ font-size:8.4pt; color:{INK2}; margin-top:14px; border-top:1px solid {GRID}; padding-top:6px; }}
.avoid {{ page-break-inside:avoid; }}
</style></head><body>

<div class="hero">
  <h1>Báo cáo triển khai tích hợp đối tác</h1>
  <div class="sub">{PARTNER} · MOCK Open API · Kỳ báo cáo {REPORT_DATE} · Người lập: {AUTHOR}</div>
</div>
<div class="note"><b>Lưu ý:</b> toàn bộ hệ thống, dữ liệu giao dịch và đối tác trong báo cáo này là <b>mô phỏng</b> cho mục đích học tập.
Các nguyên nhân nêu ở mục 3 là suy luận có thể xảy ra, chưa được kiểm chứng trên hệ thống thật.</div>

<h2>1. Tóm tắt</h2>
<div class="kpis">
  <div class="kpi"><div class="v">{n_pass}/{n_tc}</div><div class="l">test case UAT đạt ({vn_pct(n_pass/n_tc*100)})</div></div>
  <div class="kpi"><div class="v">{len(bugs)}</div><div class="l">lỗi ghi nhận<br>{sev_text}</div></div>
  <div class="kpi"><div class="v">{vn_pct(n_ok/total*100)}</div><div class="l">{n_ok}/{total} giao dịch khớp giữa hai bên</div></div>
  <div class="kpi"><div class="v">{len(lech)}</div><div class="l">giao dịch lệch (+{n_dup} dòng ghi trùng phía đối tác)</div></div>
</div>
<ul>
  <li><b>UAT:</b> lần chạy đầu {n_pass}/{n_tc} test case đạt. {n_fail} test case không đạt, tương ứng {len(bugs)} lỗi, trong đó mức cao: {high_text}.{retest_text}</li>
  <li><b>Đối chiếu:</b> {len(lech)}/{total} giao dịch lệch ({vn_pct(len(lech)/total*100)}), chia thành 4 nhóm; ngoài ra đối tác ghi trùng {n_dup} dòng.</li>
  <li><b>Rủi ro lớn nhất:</b> {len(g4_failed)} giao dịch ngân hàng đã SUCCESS ({vn_int(int(g4_failed['amount_bank'].sum()))} đ) nhưng đối tác ghi FAILED, khách có thể thanh toán lại và bị trừ tiền hai lần.</li>
  <li><b>Đề xuất chính:</b> sửa các lỗi lệch tài liệu trước khi go-live, yêu cầu đối tác tra trạng thái định kỳ cho giao dịch PENDING, và đối soát tự động hằng ngày.</li>
</ul>

<h2>2. Kết quả kiểm thử UAT</h2>
<p>Bộ {n_tc} test case được viết theo tài liệu hướng dẫn tích hợp và chạy tự động bằng pytest trên môi trường sandbox. Test không đạt nghĩa là hệ thống trả khác với tài liệu.</p>
<figure class="avoid"><img src="data:image/png;base64,{b64('uat_theo_nhom.png')}">
<figcaption>Hình 1. Số test case theo nhóm chức năng, kết quả lần chạy đầu. Màu cam là các test không đạt.</figcaption></figure>
<table class="avoid"><tr><th>Mã lỗi</th><th>Test</th><th>Mô tả</th><th>Mức độ</th><th>Trạng thái</th></tr>{bug_rows}</table>

<h2 class="pb">3. Đối chiếu giao dịch ngày {REPORT_DATE}</h2>
<p>Ngân hàng ghi nhận {len(bank)} giao dịch, đối tác ghi {len(partner)} dòng ({len(pd_)} giao dịch sau khi bỏ dòng trùng). Hai bên được đối chiếu theo mã <code>partner_ref</code>; tổng cộng {total} giao dịch khác nhau.</p>
<div class="cols">
<figure class="avoid"><img src="data:image/png;base64,{b64('lech_theo_nhom.png')}">
<figcaption>Hình 2. Số giao dịch lệch theo nhóm.</figcaption></figure>
<figure class="avoid"><img src="data:image/png;base64,{b64('ma_tran_trang_thai.png')}">
<figcaption>Hình 3. Ma trận trạng thái giữa hai bên. Ô xám là khớp, ô xanh là lệch (đậm hơn là nhiều hơn). {len(g['g3'])} giao dịch lệch số tiền nằm trong ô SUCCESS–SUCCESS.</figcaption></figure>
</div>

<h3>Phân tích từng nhóm lệch</h3>
<table class="cause"><colgroup><col style="width:13%"><col style="width:6%"><col style="width:11%"><col style="width:19%"><col style="width:24%"><col style="width:20%"><col style="width:7%"></colgroup><tr><th>Nhóm</th><th>Số GD</th><th>Giá trị</th><th>Nguyên nhân có thể</th><th>Rủi ro</th><th>Hướng xử lý</th><th>Ưu tiên</th></tr>{cause_rows}</table>

<h2 class="pb">4. Tiến độ onboard</h2>
<p>Theo checklist onboard đối tác (5 giai đoạn):</p>
<table class="avoid"><tr><th style="width:24%">Giai đoạn</th><th style="width:16%">Trạng thái</th><th>Ghi chú</th></tr>{progress_rows}</table>

<h2 class="avoid">5. Khuyến nghị</h2>
<ol class="avoid">
  {rec1}
  <li><b>Giao dịch PENDING:</b> đối tác gọi API tra trạng thái định kỳ đến khi có kết quả cuối, không tự coi là thành công hay thất bại.</li>
  <li><b>Timeout (504):</b> gửi lại với cùng <code>partner_ref</code>, không tạo mã mới, để tránh trừ tiền hai lần.</li>
  <li><b>Đối soát hằng ngày</b> bằng script tự động thay vì chờ khiếu nại; đặt ngưỡng cảnh báo khi tỷ lệ lệch vượt mức thỏa thuận.</li>
  <li><b>Tài liệu và FAQ:</b> bổ sung các tình huống lệch trên vào câu hỏi thường gặp để đối tác tự xử lý.</li>
</ol>

<div class="foot"><b>Phạm vi và hạn chế.</b> Dữ liệu một ngày ({REPORT_DATE}), {total} giao dịch, sinh giả lập với các lỗi được cài sẵn để minh họa quy trình đối chiếu.
Tỷ lệ lệch và các con số trong báo cáo không phản ánh hệ thống ngân hàng thực tế.</div>
</body></html>"""

html_path = OUT / "bao_cao_trien_khai.html"
html_path.write_text(html, encoding="utf-8")
print("Da tao:", html_path)

# ---------- 6. PDF (neu co Chrome/Edge) ----------
cands = [shutil.which(x) for x in ["google-chrome", "chromium", "chromium-browser", "chrome", "msedge"]]
cands += [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
          r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
          r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
          r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
          "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"]
browser = next((c for c in cands if c and os.path.exists(c)), None)
pdf_path = OUT / "bao_cao_trien_khai.pdf"
if browser:
    cmd = [browser, "--headless", "--disable-gpu", "--no-sandbox", "--no-pdf-header-footer",
           f"--print-to-pdf={pdf_path.resolve()}", html_path.resolve().as_uri()]
    try:
        subprocess.run(cmd, check=True, capture_output=True, timeout=120)
        print("Da tao:", pdf_path)
    except Exception as e:
        print("Khong tao duoc PDF tu dong:", e, "\nHay mo file .html bang trinh duyet va bam Ctrl+P > Save as PDF.")
else:
    print("Khong tim thay Chrome/Edge. Hay mo file .html bang trinh duyet va bam Ctrl+P > Save as PDF.")
