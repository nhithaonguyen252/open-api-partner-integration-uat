# Checklist onboard đối tác tích hợp - MOCK Open API (mô phỏng)

> Tài liệu dự án cá nhân, quy trình mô phỏng.

**Đối tác:** Ví ABC  **Ngày bắt đầu:** __22__/__12__/___2026___  **Người phụ trách:** __Thảo Nhi__
## Giai đoạn 1 - Tiếp nhận yêu cầu
- [v] Ghi nhận thông tin đối tác: tên, đầu mối liên hệ, mục đích tích hợp
- [v] Xác nhận API cần dùng (tạo giao dịch / kiểm tra trạng thái / số dư)
- [v] Ước tính số lượng giao dịch dự kiến mỗi ngày
- [v] Chuyển yêu cầu cho nhân sự phụ trách

**Ghi chú**
- Đầu mối: anh Minh (Ví ABC), minh@abc.example
- Mục đích: cho phép khách nạp tiền từ tài khoản ngân hàng vào ví
- API cần dùng: tạo giao dịch, kiểm tra trạng thái
- Dự kiến: khoảng 2.000 giao dịch/ngày

## Giai đoạn 2 - Chuẩn bị
- [v] Gửi hướng dẫn tích hợp (`integration_guide.md`)
- [v] Cấp thông tin sandbox: Base URL, token, tài khoản test
- [] Đối tác xác nhận đã đọc tài liệu và đã hiểu bảng mã lỗi

## Giai đoạn 3 - Tích hợp và UAT
- [ ] Đối tác hoàn thành kết nối thử thành công (gọi được API số dư)
- [ ] Chạy đủ bộ test case UAT (bảng test case)
- [ ] Mỗi test có kết quả Đạt/Không đạt và bằng chứng (ảnh, log)
- [ ] Lỗi phát sinh được ghi vào bug log, có người phụ trách xử lý
- [ ] Tất cả lỗi mức Cao/Nghiêm trọng đã đóng

## Giai đoạn 4 - Đối chiếu và nghiệm thu
- [ ] Đối chiếu dữ liệu giao dịch giữa hai bên, không còn giao dịch lệch chưa giải thích
- [ ] Hai bên xác nhận kết quả UAT
- [ ] Biên bản nghiệm thu được ký/xác nhận

## Giai đoạn 5 - Go-live và bàn giao
- [ ] Cấp thông tin môi trường chính thức
- [ ] Xác nhận giao dịch thật đầu tiên thành công
- [ ] Bàn giao đầu mối hỗ trợ và quy trình báo lỗi
- [ ] Lên lịch báo cáo định kỳ (số giao dịch, tỷ lệ lỗi)

## Ghi chú
____________________________________________
