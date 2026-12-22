# Trang web TradeScope Apps

Trang web được dựng tự động. Mỗi app là một thư mục trong `apps/`. Đẩy thay đổi lên nhánh `main`, vài phút sau trang tự cập nhật. Không sửa tay trang HTML nào.

## Địa chỉ của một app

Ví dụ thư mục `apps/aupip`:

| Địa chỉ | Dùng để |
|---|---|
| `/aupip/privacy/` | Điền vào ô Chính sách quyền riêng tư trên Google Play và trong app. Tự mở đúng ngôn ngữ của người xem, không có thì tiếng Anh |
| `/aupip/terms/` | Điều khoản sử dụng, cũng tự chọn ngôn ngữ |
| `/aupip/privacy/vi/`, `/aupip/terms/ja/` | Một ngôn ngữ cố định |
| `/aupip/` | Trang giới thiệu app |

## Thêm app mới

1. Chép `apps/_mau` thành `apps/ten-app` (chữ thường, số, dấu gạch ngang; đặt rồi thì đừng đổi vì link sẽ hỏng).
2. Sửa `app.json`: tên, mã gói, danh mục, màu, ngày cập nhật. `store` là link Google Play, để trống thì không hiện nút.
3. Thêm `icon.webp` (vuông, khoảng 160 × 160).
4. `listing/<ngôn ngữ>.txt`: dòng 1 là tên, cách một dòng trống là mô tả ngắn, cách một dòng trống là mô tả đầy đủ. App có ngôn ngữ nào thì thêm file ngôn ngữ đó. Bắt buộc có `en.txt`.
5. Chính sách và điều khoản, chọn một trong hai cách:
   - **Ghép từ đoạn có sẵn**: khai báo ở `privacy` và `terms` trong `app.json`. Đoạn chung nằm ở `lang/<ngôn ngữ>.json` và đã có đủ 18 ngôn ngữ. Tên bắt đầu bằng `@` là đoạn riêng của app, viết trong `texts/<ngôn ngữ>.json`.
   - **Viết riêng hoàn toàn**: đặt file `privacy/<ngôn ngữ>.html` và `terms/<ngôn ngữ>.html`. Có file này thì phần ghép bị bỏ qua (Engmio dùng cách này).
6. Ảnh chụp màn hình (tùy chọn): `shots/vi-1.webp`, `shots/vi-2.webp`… Nên rộng khoảng 420 px, dưới 40 KB mỗi ảnh.

Chỉ khai báo dịch vụ app thật sự dùng. Các dịch vụ có sẵn: `admob`, `analytics`, `config`, `billing`. Dịch vụ khác khai báo trong `services` của `app.json`, rồi viết `<tên>_data` và `<tên>_use` trong `texts/`.

## Khi có lỗi

Thiếu bản dịch, thiếu biểu tượng hay sai tên thì bước dựng dừng lại, ghi rõ chỗ sai trong tab **Actions**, và trang đang chạy giữ nguyên bản cũ.

Xem thử trên máy: `python3 build.py`, rồi `python3 -m http.server -d dist 8000`.

## Không được xóa

- `static/app-ads.txt`: AdMob dùng để xác nhận quảng cáo của mọi app.
- `static/google51dd2fcdcbc30a72.html`: Google dùng để xác minh trang web.
- `legacy_anchors` của Aupip, Engmio và `redirects` trong `site.json`: giữ cho link cũ `privacy-policy.html`, `terms-of-use.html` còn chạy.

GitHub Pages giới hạn trang web 1 GB. Ảnh chụp màn hình là phần nặng nhất; bước dựng sẽ báo khi gần chạm giới hạn.
