# Báo cáo thiết kế — Lab 11: RESTful Web Service & OpenAPI (Richardson Level 2+)

## 1. Mục tiêu
Xây dựng dịch vụ quản lý đơn hàng `/api/v1/orders` theo phong cách REST, đạt
Richardson Maturity Level 2 (dùng đúng HTTP verb + status code theo tài nguyên)
và bổ sung HATEOAS `_links` (Level 3 ở mức kiểm soát chuyển trạng thái). Dịch vụ
có xác thực JWT và hợp đồng API mô tả bằng OpenAPI 3.0.

## 2. Kiến trúc
- `app.py`: ứng dụng Flask 3, lưu trữ trong bộ nhớ (`_orders`), khóa `threading.Lock`
  bảo vệ vùng dữ liệu dùng chung.
- `openapi.yaml`: hợp đồng OpenAPI 3.0.3 mô tả toàn bộ path, schema, security scheme
  `bearerAuth` và các mã lỗi 400/401/404/409.
- `run_demo.py`: khởi chạy server dạng tiến trình con và gọi HTTP thật qua `urllib`.
- `test_lab11.py`: kiểm thử tự động bằng Flask test client (5 nhóm test).

## 3. Thiết kế tài nguyên & HTTP
| Method | Path | Ý nghĩa | Mã thành công | Mã lỗi |
|---|---|---|---|---|
| POST | `/api/v1/auth/token` | Cấp JWT | 200 | 400 |
| GET | `/api/v1/orders` | Danh sách đơn + `_links` collection | 200 | — |
| POST | `/api/v1/orders` | Tạo đơn (PENDING) | 201 | 400, 401 |
| GET | `/api/v1/orders/{id}` | Xem một đơn | 200 | 404 |
| PUT | `/api/v1/orders/{id}` | Sửa đơn PENDING | 200 | 400, 401, 404, 409 |
| DELETE | `/api/v1/orders/{id}` | Xóa đơn PENDING/CANCELLED | 200 | 401, 404, 409 |
| POST | `/api/v1/orders/{id}/pay` | PENDING → PAID | 200 | 401, 404, 409 |
| POST | `/api/v1/orders/{id}/ship` | PAID → SHIPPED | 200 | 401, 404, 409 |
| POST | `/api/v1/orders/{id}/cancel` | PENDING/PAID → CANCELLED | 200 | 401, 404, 409 |

Máy trạng thái: `PENDING → PAID → SHIPPED`, nhánh `PENDING/PAID → CANCELLED`.
Mọi chuyển trạng thái không hợp lệ (ví dụ xóa đơn PAID, pay lần hai, ship đơn
CANCELLED) trả `409 Conflict` kèm `current_state` và `allowed_from`.

## 4. HATEOAS `_links`
`serialize()` tính `_links` từ trạng thái hiện tại: đơn PENDING có `pay`, `cancel`,
`update`, `delete`, `self`, `collection`; đơn PAID có `ship`, `cancel`, `self`;
SHIPPED/CANCELLED chỉ còn `self` và `collection`. Client khám phá hành động kế
tiếp từ response thay vì hard-code URL.

## 5. Xác thực JWT
- Thuật toán HS256, cài bằng thư viện chuẩn (`hmac`, `hashlib`, `base64`) — không
  cần PyJWT. Token gồm `sub`, `role`, `iat`, `exp`, `jti`.
- `auth_filter()` kiểm tra `Authorization: Bearer <token>`, chữ ký (`compare_digest`),
  `alg`, hạn `exp` và danh sách thu hồi `jti`. Áp dụng cho POST/PUT/DELETE; GET công khai.
- Token sai/thiếu trả `401 Unauthorized`; mọi lời gọi được ghi log `[AUTH]`.

## 6. Xử lý lỗi & logging
- Lỗi trả JSON nhất quán `{error, message}`; bộ xử lý 400/404/405 toàn cục.
- `after_request` ghi mọi request dạng `[HTTP METHOD /path] -> status`; luồng nghiệp vụ
  ghi `JWT Validated | State Updated to ...` và `409 Conflict | Cannot delete paid order`.
- Toàn bộ output được lưu trong `trace_output.log`.

## 7. Kiểm thử
`run_demo.py` xác nhận đủ 14 kịch bản (201/200/400/401/404/409). `test_lab11.py`
kiểm tra vòng đời đơn, yêu cầu xác thực, xung đột trạng thái, validate và JWT lỗi.
