# 2HMuse

Bản tùy chỉnh Muse2API dùng cho quy trình tạo video hàng loạt của 2H.

Phiên bản hiện tại: **1.7.1**. Xem [lịch sử thay đổi](CHANGELOG.md).

## Tính năng

- File TXT nhiều prompt + thư mục ảnh đánh số; hỗ trợ `1.jpg` và `1a.jpg`.
- Tối đa 12 video được ghi nhận mỗi tài khoản, tối đa 6 video đồng thời.
- Giữ nguyên tài khoản Disabled; xóa cooldown không tự bật lại.
- Tiếp tục tiến trình, bỏ qua video đã xong, khôi phục video có sẵn.
- Tải ZIP một phần ngay khi có video hoàn thành; giữ đúng số thứ tự gốc.
- Đăng nhập lại bằng email/OTP từ file, phân biệt checkpoint bảo mật.
- Docker và tùy chọn VPN Surfshark dùng chung.

## Chạy bằng Docker

```sh
cp .env.example .env
# Sửa MUSE2API_KEY thành khóa riêng của bạn trong .env.
docker compose up -d --build
```

Mở http://localhost:18610/admin và nhập khóa trong `.env`.
Repo không chứa tài khoản, cookie, khóa, video hoặc lịch sử tác vụ.
Để tiếp tục dữ liệu cũ trên máy, dùng thư mục dự án đang chạy; không khởi động bản sao song song trên cùng cổng.

### VPN tùy chọn

Tạo `surfshark.env` riêng trong thư mục dự án:

```dotenv
OPENVPN_USER=your_manual_setup_username
OPENVPN_PASSWORD=your_manual_setup_password
SERVER_COUNTRIES=United States
```

```sh
docker compose -f docker-compose.yml -f docker-compose.vpn.yml up -d --build
```

Không commit file này. Dùng thông tin Manual setup của Surfshark.
Không chia sẻ `.env`, `data/`, file tài khoản hoặc hồ sơ trình duyệt.

## Hướng dẫn

- [Tạo video hàng loạt](README-BATCH-VIDEO-VI.md)
- [Nhập tài khoản và đăng nhập OTP](README-IMPORT-ACCOUNTS-VI.md)
- [Thiết lập Surfshark](README-SURFSHARK-VI.md)
- [Tài liệu gốc](README-UPSTREAM.md)

Giao diện chạy hiện tại nằm trong `admin.html`. Thư mục `web/` là nguồn giao diện upstream;
không chạy lại `tools/build_admin.py` trước khi đồng bộ các thay đổi tùy chỉnh vào đó.
Đây là repo private: cập nhật bằng Git có xác thực; không dùng nút cập nhật từ repo công khai upstream.

## Nguồn gốc và giấy phép

Dựa trên [czg86389-hub/muse2api](https://github.com/czg86389-hub/muse2api).
Giữ nguyên giấy phép MIT và thông báo bản quyền trong [LICENSE](LICENSE).
