# Tạo video hàng loạt từ TXT và thư mục ảnh

Mở http://localhost:18610/admin → API Playground → Tạo video hàng loạt.

1. Chuẩn bị TXT UTF-8: mỗi prompt là một đoạn, ngăn cách bằng dòng trống. Nếu mỗi prompt chỉ có một dòng, chọn “Mỗi dòng một prompt”. Chế độ tự động ưu tiên dòng trống; không có dòng trống thì tách từng dòng.
2. Chọn thư mục ảnh có 1.jpg, 2.jpg… Hỗ trợ JPEG/PNG/WebP/GIF, tối đa 40 MiB mỗi ảnh. Ảnh nằm trực tiếp trong thư mục. Bỏ qua .DS_Store, tệp không liên quan và thư mục con. Trùng số ảnh (ví dụ 1.jpg + 1.png) hoặc thiếu ảnh sẽ chặn bắt đầu.
3. Chọn thời lượng và tỷ lệ, bấm **Kiểm tra file**. Xem bảng prompt → ảnh → tên video.
4. Bấm **Bắt đầu / Tiếp tục**. Chạy tối đa 6 video đồng thời, mỗi video có chat riêng. Một tài khoản xử lý 2 lượt 6 video; đủ 12 video được ghi nhận thì Disabled và chuyển tài khoản khác. Hạn mức này được lưu qua các lần chạy, không tự đặt lại theo ngày. Tối đa 100 prompt/đợt. Giữ tab mở để gửi các video tiếp theo.
5. Kết thúc sẽ tải `muse-videos.zip`, bên trong là `1.mp4`, `2.mp4`… Nếu tải bị chặn, bấm **Tải ZIP**. Trình duyệt lưu vào nơi tải xuống thông thường.

- Cột **Chạy** cho phép chọn/bỏ từng video. Video hoàn thành tự bỏ chọn và không tạo lại. Lựa chọn được lưu cùng tiến độ. Nếu 1a, 2a đã làm xong ở ngoài đợt này, bỏ chọn hai hàng đó rồi bấm **Bắt đầu / Tiếp tục**. Nút **Chọn video chưa xong** chọn lại các hàng còn lại; **Bỏ chọn tất cả** để tự chọn những hàng cần làm.

## Dừng / mất kết nối / chạy lại

- **Dừng** ngừng theo dõi và không gửi video tiếp theo; video đã gửi vẫn chạy trên máy chủ.
- Để tiếp tục, chọn lại đúng TXT, ảnh, thời lượng, tỷ lệ; bấm Kiểm tra file rồi Bắt đầu / Tiếp tục. Ảnh được kiểm tra bằng SHA-256; mã tác vụ đã có được kiểm tra lại, không tạo trùng.
- Tiến độ lưu trong trình duyệt của địa chỉ đang dùng. Giữ cùng hồ sơ Chrome và cùng địa chỉ (localhost và 127.0.0.1 có vùng lưu khác nhau); không xóa dữ liệu trang.
- Chỉ lưu prompt, tên ảnh, mã tác vụ và trạng thái vào tiến độ; không lưu ảnh Base64 hay API Key vào tiến độ đợt.
- **Thử lại video lỗi** chỉ chọn các video máy chủ xác nhận failed, giữ nguyên video thành công. Bấm Bắt đầu / Tiếp tục để thực hiện.
- Nếu mất phản hồi ngay lúc gửi yêu cầu, tool dừng ở trạng thái unknown thay vì gửi trùng. Đối chiếu trong Task records; dùng **Gắn mã tác vụ đã tạo** sau khi xác nhận đúng ảnh và prompt, rồi tiếp tục.
- Có thể tải ZIP ngay khi có ít nhất một video hoàn thành, kể cả đang chạy. ZIP chỉ chứa video đã xong, giữ nguyên số thứ tự gốc (không đánh lại số khi có video còn thiếu). Không xóa tác vụ hoặc file video trong Media Library trước khi tải ZIP.

## Cập nhật Docker sau khi sửa mã

`docker compose up -d --build` tại thư mục repo, khi không có tác vụ đang chạy. Thay đổi được lưu trong app.py và admin.html; cập nhật mã upstream sau này có thể cần giữ lại các thay đổi này.

## Hạn mức và chuyển tài khoản

- `Tool · 24h` chỉ đếm video hoàn thành qua instance này trong 24 giờ, không phải số video còn lại; không phản ánh video đã tạo trên Muse hoặc công cụ khác.
- Khi Muse báo hết hạn mức (kể cả `video_daily_budget_exhausted` hay thông báo giới hạn 7 ngày), tài khoản đó bị khóa khỏi lượt chọn video cho đến khi bạn chủ động mở lại sau khi xác nhận hạn mức phục hồi; video lỗi chuyển sang tài khoản đang bật khác. Video đã được nhận ở các chat còn lại vẫn có thể hoàn thành. Nếu không có tài khoản dự phòng đang bật và khả dụng, tác vụ báo lỗi.
- Đăng nhập còn tốt hoặc một video đang chạy hoàn thành muộn không tự mở khóa tài khoản đã báo limit. Tài khoản báo hết hạn mức bị Disabled trong Account Pool cho cả video/ảnh/chat; chỉ mở lại sau khi kiểm tra hạn mức. Lỗi chờ quá lâu vẫn đổi tài khoản sau tối đa 8 phút mỗi lần thử.
- Năm chat dùng thêm RAM; tốc độ còn phụ thuộc hàng chờ và giới hạn đồng thời của Muse.
- Nếu theo dõi video đơn mất mạng nhiều lần, nút chuyển thành **Tiếp tục theo dõi tác vụ cũ**. Nút này kiểm tra cùng mã tác vụ, không gửi lại yêu cầu tạo video.

## Ảnh Đức và Séc trong cùng thư mục

Chọn **Bộ ảnh / ngôn ngữ** trước khi Kiểm tra file:

- Đức: prompt 1 → 1.jpg → 1.mp4; chỉ lấy tên số, bỏ qua tên có a.
- Séc: prompt 1 → 1a.jpg → 1a.mp4; chỉ lấy tên có a, bỏ qua ảnh Đức.
- Áp dụng tương tự JPEG/PNG/WebP/GIF. Mỗi lần dùng một file TXT cho ngôn ngữ đã chọn; tool không tự dịch prompt.
- ZIP của Séc là muse-videos-cs.zip. Tiến độ Đức và Séc được phân biệt, kể cả nội dung ảnh giống nhau.

- Khi Muse trả lời rõ video không khả dụng theo tài khoản/quốc gia/khu vực (kể cả bằng tiếng Việt), tool dừng chờ tài khoản đó, tạm loại khỏi lượt chọn video và thử tài khoản khác trong ngân sách tác vụ. Điều này không bảo đảm các tài khoản khác được Muse cấp khả năng tạo video. Từ chối do nội dung/chính sách không áp dụng cơ chế đổi tài khoản này.

## Số video trong Media Library

Video hàng loạt lưu nhãn `1.mp4`, `2.mp4` hoặc `1a.mp4`, `2a.mp4`. Media Library hiện số, mã đợt, mã tác vụ và phần đầu prompt; tải từng file cũng dùng tên có số. Tệp nội bộ giữ mã duy nhất để các đợt không ghi đè nhau. Với video cũ, chọn lại đúng TXT/thư mục và bấm Kiểm tra file để đồng bộ số từ tiến độ đã lưu; không tạo lại video.

## Tùy chỉnh câu hướng dẫn Muse

Trong API Playground, phần tạo video hàng loạt, bật **Tùy chỉnh câu hướng dẫn gửi Muse**.
Điền mẫu có `{prompt}` để chèn nguyên văn prompt từ TXT. Các biến khác: `{duration}`,
`{aspect_ratio}`, `{resolution}`, `{reference_instruction}`, `{channel_instruction}`.
Ví dụ: `Dùng ảnh vừa tải làm khung đầu. Tạo video {duration} giây, {aspect_ratio}. {prompt}`.
Dùng riêng `{prompt}` để không thêm bất kỳ câu mặc định nào. Mẫu tùy chỉnh thay toàn bộ
phần hướng dẫn mặc định. Bỏ chọn để dùng cách cũ. Mẫu lưu ở trình duyệt.
Thay mẫu sẽ tạo tiến độ riêng; muốn tiếp tục đợt cũ thì giữ đúng mẫu cũ.

## Muse báo đã xong nhưng chưa có video trong tool

Tool nhận cả thẻ video và thẻ tệp MP4. Khi thẻ có đường dẫn tệp thành phẩm,
tool đọc đúng tệp đó qua phiên Muse hiện tại và kiểm tra video bằng ffprobe;
không lấy lời nhắn “đã hoàn thành” làm bằng chứng. Tệp đọc thiếu bị loại bỏ.
Sau khi khôi phục tác vụ cũ trên máy chủ, tải lại trang và bấm **Kiểm tra file**
với bộ TXT/ảnh cũ để đồng bộ trạng thái rồi tải ZIP, không gửi tạo lại.

Khi chạy lại các lỗi rải rác, tool gom các video được chọn chưa xong thành nhóm tối đa 6,
không chia nhóm theo vị trí 1–6/7–12 của bảng gốc. Tên video và mã tác vụ cũ được giữ nguyên.
Nếu còn dưới 6 video cần xử lý thì lượt cuối chạy đúng số còn lại.
