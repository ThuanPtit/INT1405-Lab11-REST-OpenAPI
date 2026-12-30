# LAB 11 — RESTful Order Management & OpenAPI Simulator

## 1. Thông tin trường, khoa và sinh viên

- **Khoa:** Công nghệ Thông tin 2
- **Trường:** Học viện Công nghệ Bưu chính Viễn thông – Phân hiệu Thành phố Hồ Chí Minh
- **Mã sinh viên:** N23DCCN059
- **Họ và tên:** Lê Bá Thuần
- **Email:** n23dccn059@student.ptithcm.edu.vn

## 2. Thông tin học phần

- **Mã học phần:** INT1405
- **Tên học phần:** Hệ thống Phân tán (Distributed Systems)

## 3. Bài giảng

Lecture 11 – RESTful Order Management & OpenAPI Simulator.

## 4. Chương sách

PDF đề bài giữa kỳ không ghi số chương sách cụ thể cho từng lab (chỉ ghi Lecture 11). Tài liệu tham khảo: Tanenbaum & van Steen – _Distributed Systems_, phần về Web-based systems / RESTful architectures (Richardson maturity model, HATEOAS).

## 5. Chủ đề kiến thức

Dịch vụ REST đạt Richardson Level 2+, ngữ nghĩa HTTP verb (GET/POST/PUT/DELETE), mã trạng thái 2xx/4xx, HATEOAS `_links`, xác thực JWT Bearer, đặc tả OpenAPI 3.0.

## 6. Mô tả bài tập được giao

**Đề bài:** Richardson Level 2+ REST service (/api/v1/orders) with HTTP status codes, HATEOAS \_links, JWT auth, and OpenAPI 3.0 YAML.

Yêu cầu:

- Thiết kế resource `/api/v1/orders` với đúng ngữ nghĩa các verb `GET`, `POST`, `PUT`, `DELETE` và status code phù hợp (`200`, `201`, `400`, `401`, `404`, `409`).
- Nhúng `_links` (HATEOAS) trong response cho các chuyển trạng thái hợp lệ: Pay, Cancel, Ship.
- Bộ lọc xác thực JWT Bearer và xử lý lỗi 401 (thiếu/sai token), 409 (xung đột trạng thái).
- Xuất hợp đồng OpenAPI 3.0 YAML và tài liệu API rõ ràng.
- Có báo cáo cấu trúc code & design report.

**Sản phẩm cần nộp:** mã nguồn REST service, đặc tả OpenAPI 3.0 YAML, log trace thực thi HTTP.

**Rubric:**

- RESTful Resource Design & HTTP Verb Semantics (35%): GET, POST, PUT, DELETE trên `/api/v1/orders` với 2xx/4xx đúng.
- HATEOAS Hypermedia Links & State Transitions (25%): `_links` cho các chuyển trạng thái hợp lệ (Pay, Cancel, Ship).
- JWT Authentication Filter & Error Handling (25%): xác thực Bearer JWT, xử lý 401/409.
- OpenAPI 3.0 Contract Specification & Documentation (15%): xuất OpenAPI 3.0 YAML hợp lệ + tài liệu API.
- Code Structure & Design Report (10%): code gọn, có design report và checklist kiểm chứng.

## 7. Mục tiêu bài tập

- Cài đặt state machine đơn hàng: `PENDING → PAID → SHIPPED`, `PENDING/PAID → CANCELLED`; mọi chuyển trạng thái sai trả `409 Conflict`.
- Trả `_links` động theo trạng thái hiện tại (ví dụ order `PENDING` có `pay/cancel/delete/update/self`, `PAID` có `ship/cancel/self`...).
- Bảo vệ các endpoint ghi bằng JWT HS256 (stdlib `hmac`), thiếu/sai token trả `401`.
- Cung cấp `openapi.yaml` (OpenAPI 3.0.3) khớp với route thực tế và demo HTTP thật có trace.

## 8. Công nghệ sử dụng

| Thành phần    | Công nghệ                                                                                    |
| ------------- | -------------------------------------------------------------------------------------------- |
| Ngôn ngữ      | Python 3.10+                                                                                 |
| Web framework | Flask (xem `requirements.txt`), JWT HS256 tự cài bằng `hmac` + `hashlib` (không cần `PyJWT`) |
| Đặc tả        | `openapi.yaml` — OpenAPI 3.0.3                                                               |
| Test/demo     | `test_lab11.py` (5 test), `run_demo.py` (demo HTTP thật trên server nội bộ)                  |

| File               | Vai trò                                                                                      |
| ------------------ | -------------------------------------------------------------------------------------------- |
| `app.py`           | Flask app: route `/api/v1/orders`, JWT HS256, state machine, HATEOAS `_links`, xử lý lỗi     |
| `openapi.yaml`     | Hợp đồng OpenAPI 3.0.3 (6 path: auth/token, orders, orders/{orderId}, pay, ship, cancel)     |
| `requirements.txt` | `Flask>=3.0`, `PyYAML>=6.0`                                                                  |
| `run_demo.py`      | Demo HTTP thật 14 bước (auth → create → validate → transition → conflict → not found → list) |
| `test_lab11.py`    | 5 test tự động                                                                               |
| `DESIGN_REPORT.md` | Báo cáo thiết kế + checklist kiểm chứng                                                      |
| `trace_output.log` | Log console của lần chạy demo                                                                |
| `run_demo.bat`     | Chạy nhanh trên Windows                                                                      |

## 9. Hướng dẫn cài đặt môi trường

1. Cài Python 3.10+ và mở PowerShell mới.
2. Tạo môi trường ảo (khuyến nghị) và cài thư viện:

   ```powershell
   cd D:\HocPhan_2026-2027\CacHeThongPhanTan\giuaKy\lab11_restful_openapi
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

   (Nếu không dùng venv vẫn được, chỉ cần `pip install -r requirements.txt`.)

## 10. Hướng dẫn thực thi chương trình

Chạy từ thư mục `lab11_restful_openapi` (PowerShell):

```powershell
python run_demo.py          # demo HTTP thật, in log + lưu trace_output.log
python test_lab11.py        # kiểm thử tự động
python app.py --port 8011   # chạy server trực tiếp, test bằng curl/Postman
```

Lấy token thử tay khi server đang chạy:

```powershell
curl -X POST http://127.0.0.1:8011/api/v1/auth/token -H "Content-Type: application/json" -d '{\"username\":\"alice\"}'
```

**Kết quả mong đợi khi thành công:**

- `run_demo.py` in 14 bước: `POST /api/v1/orders` không token → `401`; tạo order → `201 Created` kèm `_links`; payload sai → `400`; `PUT` order PENDING → `200`; `pay` → `PAID` + `_links=['cancel','collection','self','ship']`; xoá order PAID → `409`; pay lần nữa → `409`; `ship` → `SHIPPED`; cancel order SHIPPED → `409`; order 102 cancel → `200` → delete → `200`; `GET` không tồn tại → `404`; `GET /api/v1/orders` → `200 count=1`; kết thúc bằng dòng `DEMO COMPLETE: 200/201/400/401/404/409 all verified`.
- `python test_lab11.py` in `Ran 5 tests ... OK`.

**Lỗi thường gặp:**

| Triệu chứng                                    | Cách xử lý                                              |
| ---------------------------------------------- | ------------------------------------------------------- |
| `ModuleNotFoundError: No module named 'flask'` | Chạy `pip install -r requirements.txt`                  |
| `[WinError 10048]` port 8011 bận               | Đổi `--port 8012` cho `app.py`, hoặc đóng tiến trình cũ |
| Parser lỗi YAML khi kiểm `openapi.yaml`        | Cài `PyYAML` (đã có trong `requirements.txt`)           |
| Console lỗi font tiếng Việt                    | `chcp 65001`                                            |
