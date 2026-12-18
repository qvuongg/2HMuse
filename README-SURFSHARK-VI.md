# Surfshark riêng cho Muse2API trong Docker

Đã chuẩn bị cổng VPN Gluetun, ảnh Docker được cố định theo digest. Chỉ Muse2API đi qua cổng này; các ứng dụng khác trên Mac không đổi mạng. Giao diện giữ địa chỉ http://localhost:18610/admin.

## Điền thông tin một lần

1. Đăng nhập tài khoản Surfshark chính chủ tại https://my.surfshark.com/.
2. Vào VPN → Manual setup → Credentials, lấy Service username / Service password của OpenVPN. Không dùng email/mật khẩu đăng nhập thông thường.
3. Điền vào file ngoài mã nguồn `/Users/buiquocvuong/.config/muse2api/surfshark.env`:

```
OPENVPN_USER=service_username
OPENVPN_PASSWORD=service_password
SERVER_COUNTRIES=United States
```

Không gửi mật khẩu vào chat. File này được bảo vệ bằng quyền 600. Không chạy lệnh in cấu hình Compose đầy đủ vì nó có thể chứa mật khẩu; kiểm tra bằng `config --quiet`.

## Bật VPN sau khi không còn tác vụ đang chạy

Trong thư mục repo, chạy `python3 vpn_control.py start`.

Helper sẽ kiểm tra thông tin, đợi VPN khỏe, xác nhận IP Hoa Kỳ rồi mới chuyển Muse2API sang mạng VPN. Sau đó kiểm tra lại IP thật từ bên trong Muse2API. Nếu không xác nhận được sau khi chuyển thì dừng Muse2API, không tự quay lại đường mạng trực tiếp.

Gluetun bật firewall để chặn mạng ngoài khi VPN đứt. Cổng quản trị chỉ mở trên máy này (127.0.0.1:18610). Không công khai cổng điều khiển hoặc CDP.

Tài khoản Muse để Default network sẽ dùng VPN chung. Proxy riêng của từng tài khoản, nếu có, vẫn là cấu hình riêng; đừng coi đó là IP VPN chung. Dùng chung IP không bảo đảm tất cả tài khoản có quyền tạo video hay có hạn mức độc lập.

## Giới hạn chờ và thử lại

- Mỗi lần thử video trên một tài khoản: tối đa 480 giây cho bước chuẩn bị và đợi kết quả.
- Đến mốc này tool gửi Stop nếu có nút, rồi thử tài khoản khác trong ngân sách toàn tác vụ. Không chờ hết 960 giây trên tài khoản đầu.
- Nếu tất cả tài khoản bận, hàng đợi tìm tài khoản giới hạn 480 giây; không thể tạo ra một tài khoản rảnh bằng cách đổi tên hồ sơ.
- Tối đa hai lượt cho lỗi timeout thông thường, ngân sách tạo tổng mặc định 960 giây; lỗi hạn mức/khu vực được xử lý sớm theo cơ chế chuyển tài khoản sẵn có.
- Đã tắt hai tài khoản tạo video song song (video hedge) trong cấu hình Docker để giảm tiêu hao.
- Stop là yêu cầu dừng ở giao diện Muse; không thể bảo đảm máy chủ Muse chưa tiếp tục xử lý một tác vụ đã nhận. Vì thế có thể có video cũ hoàn thành muộn; tool chỉ lấy kết quả của lượt được xác nhận.

## Kiểm tra và chạy thử

`python3 vpn_control.py check` kiểm tra cấu hình nhưng không bật VPN. `python3 vpn_control.py status` xem trạng thái và IP.

Sau khi VPN đã được xác nhận, chạy thử một video trước. Đổi IP không bảo đảm Muse cấp quyền tạo video: tài khoản, hạn mức và hệ thống phía Muse vẫn có thể giới hạn tính năng.

Đã bật `docker-compose.override.yml` trỏ tới cấu hình VPN. Lệnh thông thường `docker compose up -d --build` sẽ giữ VPN. Không chạy riêng `docker compose -f docker-compose.yml up` vì lệnh chỉ định riêng file gốc sẽ bỏ qua override VPN.

IP đã xác nhận sau khi bật Surfshark: 45.43.14.124, US. Firewall Gluetun có chính sách OUTPUT DROP và chỉ cho Internet qua tun0 (ngoài kết nối tới máy chủ VPN). IP thực tế có thể đổi khi VPN kết nối lại.

Kiểm chứng thực tế 17/12/2026: đã tạo thành công video hướng dương trên Muse 31B qua VPN Docker, tác vụ task_807bd163d88a458fae5c, file `data/media/vpn-test.mp4`. Các tài khoản thử trước đó được Muse báo hết hạn mức video 7 ngày; đây là giới hạn riêng với vấn đề mạng/khu vực.
