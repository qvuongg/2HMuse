# Nhập file tài khoản Muse

Mở http://localhost:18610/admin → Get Cookies → Option 3.

1. Chọn **File tài khoản Muse (.txt)**, hoặc dán nguyên nội dung file vào ô cookie.
2. Hỗ trợ `Mã | Email | Link OTP | hatch_sess=...`, `Tên | cookie`, cookie thuần và JSON cookie. Mỗi tài khoản một dòng. File UTF-8, tối đa 2 MiB.
3. Bấm **Import account**. Mã ở đầu dòng trở thành tên tài khoản; cookie giữ nguyên cả ký tự mã hóa `%3A`. Email và link OTP bị loại khỏi dữ liệu lưu.
4. Xem số tài khoản mới và số trùng được bỏ qua. Cùng `hatch_sess` chỉ tạo một tài khoản; nhập lại không tự bật tài khoản đang Disabled.
5. Vào Account Pool → Test để kiểm tra phiên. Import thành công không bảo đảm phiên còn hạn hoặc còn hạn mức tạo video.

Các tài khoản mới không có proxy riêng sẽ dùng kết nối Surfshark chung của Docker. Cookie hết hạn vẫn cần đăng nhập/lấy cookie mới; file này không tự đọc OTP.

### Đăng nhập lại bằng email và OTP từ file
Trong **Get Cookies → Option 3**, chọn lại file `Mã | email | link OTP | cookie`,
rồi bấm **Đăng nhập lại bằng OTP**. Các mã phải khớp duy nhất tài khoản đã có trong Pool.
Tool xử lý lần lượt, gửi mã tới email, đọc mã mới từ link haiproxy rồi cập nhật phiên.
Không cần mở Chrome. Không lưu email hoặc link OTP vào Account Pool; file gốc vẫn ở máy bạn.
Số video đã dùng và trạng thái Disabled được giữ nguyên. Tài khoản đang bận được bỏ qua và báo lý do.
Nếu Muse yêu cầu CAPTCHA, đăng ký, điều khoản hay bước xác thực bổ sung, tool dừng riêng tài khoản đó.
**Chờ workspace** nghĩa là Muse đã chấp nhận đăng nhập nhưng chưa cấp workspace; cookie mới không đảm bảo tạo được video.
Theo dõi tiến độ ngay tại Option 3. Không bấm lại khi đợt hiện tại còn chạy.

Nếu hiện **Cần xác minh Muse**, Muse đã trả HTTP 403 `checkpointRequired`.
Mở muse.ai bằng trình duyệt, đăng nhập đúng email và tự hoàn tất các bước xác minh mà Muse hiển thị.
Sau đó chọn file và chạy lại **Đăng nhập lại bằng OTP**, hoặc nhập cookie mới và bấm **Test**.
Tool chỉ đưa tài khoản trở lại hàng chạy sau khi xác nhận workspace hoạt động; không tự giải checkpoint.
