# Hướng dẫn tích hợp - MOCK Open API (mô phỏng)

> **Lưu ý:** Đây là tài liệu của dự án cá nhân, mô phỏng quy trình tích hợp đối tác. Toàn bộ API, dữ liệu và quy tắc là giả lập, không liên quan đến hệ thống của bất kỳ ngân hàng nào.

Phiên bản: 0.1 | Cập nhật: 21/12/2026

## 1. Tổng quan

Đối tác (ví dụ ví điện tử, sàn thương mại điện tử) gọi 3 API để: tạo giao dịch chuyển tiền, kiểm tra trạng thái giao dịch và xem số dư tài khoản.

| Môi trường | Base URL |
|---|---|
| Sandbox (máy local) | `http://127.0.0.1:8000` |

Mọi request và response đều dùng JSON (`Content-Type: application/json`).

## 2. Xác thực

Mỗi request gửi kèm header:

```
Authorization: Bearer <token>
```

Token sandbox: `demo-valid-token`. Token sai hoặc thiếu sẽ nhận lỗi `401`.

## 3. Danh sách API

### 3.1 Tạo giao dịch - `POST /v1/transactions`

| Trường | Kiểu | Bắt buộc | Mô tả |
|---|---|---|---|
| `partner_ref` | string | Có | Mã giao dịch phía đối tác, **duy nhất**, dùng để chống gửi trùng |
| `from_account` | string | Có | Tài khoản nguồn |
| `to_account` | string | Có | Tài khoản nhận (phải khác tài khoản nguồn) |
| `amount` | integer | Có | Số tiền, lớn hơn 0 |
| `currency` | string | Không | Chỉ hỗ trợ `VND` (mặc định) |
| `description` | string | Không | Nội dung giao dịch |

Ví dụ request:

```json
{
  "partner_ref": "PARTNER-0001",
  "from_account": "ACC001",
  "to_account": "ACC002",
  "amount": 150000,
  "currency": "VND",
  "description": "Thanh toan don 0001"
}
```

Response thành công (`201 Created`):

```json
{
  "success": true,
  "data": {
    "transaction_id": "TXN0001",
    "partner_ref": "PARTNER-0001",
    "amount": 150000,
    "currency": "VND",
    "status": "SUCCESS",
    "created_at": "2026-12-21T10:00:00+07:00"
  }
}
```

Nếu giao dịch chưa xử lý xong, API trả `202 Accepted` với `status` là `PENDING`. Đối tác cần gọi API kiểm tra trạng thái (3.2) để biết kết quả cuối.

### 3.2 Kiểm tra trạng thái - `GET /v1/transactions/{transaction_id}`

Trả về thông tin giao dịch. `status` nhận một trong các giá trị: `SUCCESS`, `PENDING`, `FAILED`.

### 3.3 Xem số dư - `GET /v1/accounts/{account_id}/balance`

Trả về `available_balance`, `currency` và thời điểm `as_of`.

## 4. Mã lỗi

Response lỗi có dạng:

```json
{ "success": false, "error": { "code": "E409_DUPLICATE_REF", "message": "..." } }
```

| HTTP | Mã lỗi | Khi nào xảy ra | Đối tác nên làm gì |
|---|---|---|---|
| 400 | `E400_MISSING_FIELD` | Thiếu trường bắt buộc | Bổ sung trường và gửi lại |
| 400 | `E400_INVALID_AMOUNT` | Số tiền nhỏ hơn hoặc bằng 0 | Sửa số tiền |
| 400 | `E400_UNSUPPORTED_CURRENCY` | Loại tiền không phải VND | Dùng VND |
| 400 | `E400_SAME_ACCOUNT` | Tài khoản nguồn trùng tài khoản nhận | Sửa tài khoản |
| 401 | `E401_INVALID_TOKEN` | Token sai, thiếu hoặc hết hạn | Kiểm tra token |
| 404 | `E404_ACCOUNT_NOT_FOUND` | Tài khoản không tồn tại | Kiểm tra mã tài khoản |
| 404 | `E404_TXN_NOT_FOUND` | Không có giao dịch với mã này | Kiểm tra `transaction_id` |
| 409 | `E409_DUPLICATE_REF` | `partner_ref` đã dùng | **Không** tạo lại, hãy tra trạng thái giao dịch cũ |
| 422 | `E422_INSUFFICIENT_FUNDS` | Số dư không đủ | Nạp thêm hoặc giảm số tiền |
| 504 | `E504_TIMEOUT` | Hệ thống không phản hồi | Xem mục 5 |

## 5. Xử lý khi timeout (504)

Khi nhận `504`, đối tác **chưa biết** giao dịch đã được ghi nhận hay chưa. Vì vậy:

1. Không gửi lại ngay với `partner_ref` mới, vì có thể tạo giao dịch trùng và trừ tiền hai lần.
2. Gửi lại với **cùng** `partner_ref`: nếu giao dịch đã tồn tại sẽ nhận `409`, khi đó coi như giao dịch đã được ghi nhận.
3. Cuối ngày, đối tác đối chiếu danh sách giao dịch với ngân hàng để xử lý các giao dịch còn nghi vấn.

## 6. Tài khoản test (sandbox)

| Tài khoản | Số dư ban đầu |
|---|---|
| `ACC001` | 5.000.000 VND |
| `ACC002` | 1.000.000 VND |
| `ACC003` | 100.000 VND |

Để giả lập tình huống, sandbox hỗ trợ header `X-Simulate`: `timeout` (gây lỗi 504) hoặc `pending` (trả trạng thái PENDING). Header này **chỉ dùng trong sandbox**.

## Câu 1: Vì sao timeout thì gửi lại với cùng partner_ref?

Timeout nghĩa là đối tác không biết giao dịch đã được ghi nhận chưa. Có hai khả năng, và dùng cùng partner_ref xử lý được cả hai:

Giao dịch chưa được ghi nhận: gửi lại lần này tạo bình thường, không sao.
Giao dịch đã được ghi nhận: server thấy trùng mã và trả 409, nên không bị trừ tiền lần hai.

Nếu gửi lại bằng mã mới, và giao dịch đầu thực ra đã thành công, thì khách bị trừ tiền hai lần. Đây là ý tưởng gọi là chống gửi trùng (kỹ thuật gọi là idempotency).

Hạn chế bạn nên biết để nói thật khi phỏng vấn: nhận 409 chỉ cho biết giao dịch đã tồn tại, chưa cho biết nó thành công hay thất bại. Muốn chắc thì phải tra trạng thái hoặc đối soát. Chính vì vậy bước 5 của project là đối chiếu giao dịch.

## Câu 2: PENDING khác SUCCESS ở đâu, đối tác phải làm gì?

SUCCESS: tiền đã chuyển xong, đối tác có thể xác nhận đơn hàng cho khách.
PENDING: ngân hàng đã nhận yêu cầu nhưng chưa có kết quả cuối. Trong server này, tiền cũng chưa bị trừ (bạn có thể kiểm tra bằng API số dư).

Với PENDING, đối tác không được coi là thành công (nếu giao hàng ngay thì có thể mất hàng khi giao dịch sau đó thất bại) và cũng không được coi là thất bại (nếu báo hết hàng thì có thể mất đơn khi giao dịch thành công). Họ phải gọi API kiểm tra trạng thái định kỳ cho đến khi ra SUCCESS hoặc FAILED.
