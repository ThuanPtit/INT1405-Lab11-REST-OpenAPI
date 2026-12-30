# Ảnh minh chứng — LAB 11 — RESTful Order Management & OpenAPI Simulator

Thư mục này đang **trống** (chưa có ảnh thực tế). Chụp trên máy của bạn rồi lưu đúng tên dưới đây.

| Tệp | Cách chụp | Phải thấy gì |
|---|---|---|
| `demo-http.png` | Trong `lab11_restful_openapi` chạy `python run_demo.py`; chụp phần giữa/cuối output | Thấy các bước `201 Created`, `401 Unauthorized`, `400 Bad Request`, `409 Conflict`, `404 Not Found` và dòng `DEMO COMPLETE` |
| `hateoas.png` | Chụp dòng `POST /api/v1/orders/101/pay` | Thấy `status=PAID | _links=['cancel', 'collection', 'self', 'ship']` |
| `openapi.png` | Mở `openapi.yaml` bằng VS Code/Notepad hoặc dán vào editor.swagger.io; chụp | Thấy `openapi: 3.0.3` và các path `/api/v1/orders...` |
| `tests.png` | Chạy `python test_lab11.py`; chụp cửa sổ terminal | Dòng `Ran 5 tests ... OK` |

## Cách chụp nhanh trên Windows

1. `Win + Shift + S` → chọn vùng → lưu vào thư mục này với tên đúng bảng trên.
2. Hoặc `Win + PrtSc` (chụp toàn màn hình, ảnh vào `Pictures\Screenshots`), rồi copy sang đây và đổi tên.
3. Sau khi có ảnh: mở `../README.md`, mục 11, thay ghi chú bằng `![mô tả](screenshots/<tên>.png)` v.v.

Không dùng ảnh từ Internet hoặc ảnh dựng lại từ kết quả không chạy.
