# Lịch sử phiên bản

## 1.7.1 — 2026-12-26

- Disabled ngay khi nhận limit; kiểm tra lại tài khoản ngay trước khi gửi prompt và giữ trạng thái qua khởi động lại.
- Nhận diện thêm thông báo giới hạn tuần bằng Việt, Anh, Đức, Séc và Trung; phân biệt lỗi mạng, quá tải và kiểm duyệt.
- Bộ đếm riêng của tool tự đặt lại sau 7 ngày; hiển thị mốc đặt lại, không tự bật tài khoản Disabled.

## 1.7.0 — 2026-12-26

- Đồng bộ trạng thái Playground và Tasks; giữ tác vụ đang chạy trong danh sách và tránh gửi trùng khi mất kết nối.
- Nhập OTP tự động từ file TempMail.Plus 2 hoặc 3 cột; giữ nguyên tài khoản Disabled và số video đã dùng.
- Tắt video xem trước trong trình duyệt nền, giảm đọc giao diện và cuộn thừa; giữ nguyên 6 luồng.
- Disable tài khoản ngay khi nhận giới hạn video; bổ sung khôi phục video có sẵn, tùy chỉnh prompt và xóa nhiều tài khoản.

Đã kiểm thử đồng bộ trạng thái, nhập OTP, giữ nguyên Disabled, xử lý 6 luồng và tải ZIP bằng dữ liệu giả lập; không tạo thêm video thật để kiểm thử bản phát hành.
