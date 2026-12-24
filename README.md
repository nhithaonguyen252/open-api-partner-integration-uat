# Mô phỏng quy trình tích hợp đối tác qua Open API

Dự án cá nhân mô phỏng công việc của một thực tập sinh **triển khai tích hợp đối tác** trong ngân hàng: từ onboard đối tác, kiểm thử UAT, ghi nhận lỗi, đối chiếu giao dịch đến báo cáo sau triển khai.

> **Lưu ý:** toàn bộ hệ thống, API, dữ liệu giao dịch và đối tác trong dự án là **mô phỏng** cho mục đích học tập, không liên quan đến hệ thống của bất kỳ ngân hàng nào. Dự án được xây dựng với sự hỗ trợ của công cụ AI (Claude); tôi đã tự chạy, rà soát và hiểu từng phần.

## Kết quả chính

| Hạng mục | Kết quả |
|---|---|
| Test case UAT | 20 test case, lần chạy đầu 16 đạt, phát hiện 4 lỗi |
| Bug log | 4 lỗi (1 Cao, 2 Trung bình, 1 Thấp), đã sửa và đóng sau retest |
| Retest (regression) | 20/20 đạt sau khi sửa |
| Đối chiếu giao dịch | 300 giao dịch, 18 lệch (6,0%) chia 4 nhóm, cùng 2 dòng ghi trùng phía đối tác |

Báo cáo đầy đủ: [`report/bao_cao_trien_khai.pdf`](report/bao_cao_trien_khai.pdf)

![UAT theo nhóm](report/charts/uat_theo_nhom.png)
![Giao dịch lệch theo nhóm](report/charts/lech_theo_nhom.png)

## Quy trình đã thực hiện

1. **API giả** (`app.py`): 3 endpoint (tạo giao dịch, kiểm tra trạng thái, xem số dư) bằng FastAPI, có xác thực token, chống trùng `partner_ref`, kiểm tra số dư.
2. **Tài liệu** (`docs/`): hướng dẫn tích hợp có bảng mã lỗi và checklist onboard đối tác.
3. **UAT** (`tests/`, `test_cases.xlsx`, `evidence/`): 20 test case viết theo tài liệu, chạy tự động bằng pytest, có bằng chứng.
4. **Bug log** (`bug_log.xlsx`): các điểm hệ thống trả khác với tài liệu, có mức độ, trạng thái và vòng đời từ phát hiện đến đóng lỗi.
5. **Đối chiếu giao dịch** (`reconciliation.ipynb`): so khớp dữ liệu hai bên bằng pandas và SQL (SQLite), phân loại giao dịch lệch.
6. **Báo cáo** (`make_report.py` → `report/`): tổng hợp UAT, đối chiếu, nguyên nhân, khuyến nghị.

## Cấu trúc thư mục

```
├── app.py                  # API giả (FastAPI)
├── tests.http              # các request mẫu (extension REST Client)
├── tests/test_uat.py       # 20 test case tự động (pytest)
├── test_cases.xlsx         # bảng test case và kết quả
├── bug_log.xlsx            # nhật ký lỗi
├── docs/                   # hướng dẫn tích hợp, checklist onboard
├── evidence/               # ảnh bằng chứng test
├── data/                   # dữ liệu giao dịch giả của hai bên
├── gen_data.py             # sinh dữ liệu giả
├── reconciliation.ipynb    # notebook đối chiếu
├── make_report.py          # tạo báo cáo
└── report/                 # báo cáo PDF/HTML và biểu đồ
```

## Cách chạy

```bash
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

# Terminal 1: bật API giả
uvicorn app:app --reload

# Terminal 2: chạy bộ test (Swagger tại http://127.0.0.1:8000/docs)
pytest -v

# Đối chiếu: mở reconciliation.ipynb và Run All
# Báo cáo:
python make_report.py
```

## Công cụ

Python, FastAPI, pytest, pandas, SQLite, matplotlib, Excel, VS Code (REST Client, Jupyter).

## Hạn chế

- Dữ liệu một ngày, sinh giả lập với các lỗi được cài sẵn để minh họa quy trình đối chiếu; nguyên nhân lệch trong báo cáo là suy luận.
- API chỉ có 3 endpoint, dữ liệu lưu trong bộ nhớ; chưa có webhook, chữ ký số hay cơ sở dữ liệu thật.

## Tác giả

[Họ và tên của bạn] · [Email] · [LinkedIn]
