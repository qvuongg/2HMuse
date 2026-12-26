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

### File nhà cung cấp định dạng mới

Option 3 → chọn TXT → **Import account** hỗ trợ:
`email | link hộp thư | mã/thông tin bổ sung | hatch_sess=...; hatch_vml=...`.
Cookie có thể ở dạng JSON object như bộ phân tích cũ. Tool giữ nguyên giá trị cookie,
bỏ qua email/link/mã bổ sung khi lưu và tạo nhãn Muse-… từ dấu vân tay email.
Nhập lại cùng cookie bỏ qua tài khoản trùng, giữ nguyên Disabled/hạn mức.
Nút đăng nhập OTP tự động hiện hỗ trợ nhà cung cấp haiproxy ở định dạng cũ;
hộp thư toan59.site trong file mới chưa được kết nối với luồng OTP.

### File 9 phần với JSON cookie

Chọn TXT ở Option 3 rồi bấm **Import account**. Hỗ trợ cấu trúc:
`email|mật-khẩu|2FA|mã|gói|uses:…|rem:…|vm:…|[JSON cookie]`.
JSON cookie là danh sách đối tượng có `name`, `value`, `domain`, `path` như file xuất từ trình duyệt.
Chỉ cookie của muse.ai được nhập, các cookie Meta/domain khác được bỏ qua.
Mật khẩu, mã 2FA, mã bổ sung và thống kê nhà cung cấp không lưu vào Account Pool.
Không tự đặt lại hạn mức 12 video, bộ đếm đã dùng, trạng thái Disabled hoặc đánh dấu đăng nhập thành công.
Sau khi nhập có thể bấm **Test** để kiểm tra phiên thật.

### File email + mật khẩu + TempMail.Plus (không có cookie)

Hỗ trợ mỗi dòng: `email | mật-khẩu | https://tempmail.plus/en/#!`.

1. Trong **Get Cookies → Option 3**, chọn file TXT.
2. Tool tự nhận dạng và đổi nút thành **Đăng nhập OTP & nhập tài khoản**. Chọn file chưa bắt đầu đăng nhập.
3. Bấm nút đó. Tool mở hộp thư đúng email trong trình duyệt nền của Docker, yêu cầu OTP từ Muse, đọc thư mới và xác thực phiên. Không bật cửa sổ Chrome trên máy.
4. Tài khoản đăng nhập hợp lệ được thêm vào Pool với nhãn Muse-…. Tài khoản cùng nhãn được cập nhật cookie; giữ nguyên Disabled và số video đã dùng.
5. Theo dõi kết quả từng tài khoản. **Dừng sau tài khoản này** sẽ ngừng trước tài khoản kế tiếp.

Không dùng mật khẩu trong file để thử PIN hộp thư. Nếu hộp thư yêu cầu PIN/xác minh hoặc Muse yêu cầu đăng ký/checkpoint, tool báo lỗi riêng tài khoản đó. Không lấy lại mã từ thư cũ, không xóa thư. Mật khẩu và mã OTP không ghi vào log/Account Pool. Cookie phiên lưu riêng trong dữ liệu cục bộ của Docker; không chia sẻ thư mục dữ liệu này.

Các domain hộp thư được hỗ trợ: mailto.plus, fexpost.com, fexbox.org, mailbox.in.ua, rover.info, fextemp.com, any.pink, merepost.com. Link hộp thư khác chưa có bộ đọc tự động sẽ được báo rõ thay vì đoán cách lấy mã.

### File hai cột không có mật khẩu

Hỗ trợ `email|https://tempmail.plus/en/?email` ở Option 3. Dán nhiều dòng hoặc chọn TXT rồi bấm **Đăng nhập OTP & nhập tài khoản**. Tool dùng email ở cột đầu để mở đúng hộp thư và lấy mã mới; không cần mật khẩu. Dạng ba cột vẫn được hỗ trợ.
