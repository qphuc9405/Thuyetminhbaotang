# Sơ đồ Kiến trúc & Kiểm thử phục vụ Báo cáo

Thư mục này lưu trữ các sơ đồ kiến trúc, quy trình kiểm thử và triển khai ở định dạng ảnh chất lượng cao (`.png`) cùng file nguồn `.drawio` để dễ dàng chèn vào báo cáo Word/LaTeX/Slide và cập nhật lại khi cần.

| Sơ đồ | Ảnh xuất bản | Nguồn chỉnh sửa | Mục đích sử dụng |
|---|---|---|---|
| **Kiến trúc kiểm thử V-Model & CI/CD** | [v_model_architecture.png](v_model_architecture.png) | [v_model_architecture.drawio](v_model_architecture.drawio) | Trình bày mô hình kiểm thử 4 tầng (Unit → Integration → System → Acceptance) gắn với CI/CD trong báo cáo CNPM |
| **Kiến trúc ứng dụng Web theo MVC** | [mvc_architecture.png](mvc_architecture.png) | [mvc_architecture.drawio](mvc_architecture.drawio) | Trình bày tổ chức Controller (FastAPI) – View (React SPA) – Model (RAG/Services + SQLite/PostgreSQL) theo chuẩn Web MVC của Ian Sommerville |
| **Kiến trúc phần mềm** | [kien_truc_phan_mem.png](kien_truc_phan_mem.png) | [kien_truc_phan_mem.drawio](kien_truc_phan_mem.drawio) | Người dùng – Frontend – các mô-đun của Backend FastAPI – cơ sở dữ liệu, máy GPU và dịch vụ LLM |
| **Kiến trúc phân lớp** | [kien_truc_phan_lop.png](kien_truc_phan_lop.png) | [kien_truc_phan_lop.drawio](kien_truc_phan_lop.drawio) | Bốn tầng giao diện – API – dịch vụ – dữ liệu và các kiểm tra xuyên suốt |
| **Sơ đồ triển khai** | [so_do_trien_khai.png](so_do_trien_khai.png) | [so_do_trien_khai.drawio](so_do_trien_khai.drawio) | Máy chủ ảo chạy Docker Compose, máy GPU thuê, dịch vụ LLM và quy trình GitHub Actions |

## Sơ đồ UML (`uml/`)

Bộ sơ đồ thiết kế dùng trong báo cáo cuối kỳ CNPM, khớp với hệ thống đang chạy: 6 địa điểm, lịch sử trò chuyện theo tài khoản (CSDL 18 bảng), LLM trên máy GPU thuê với Groq và Gemini dự phòng. Mỗi sơ đồ có ảnh `.png` và file `.drawio` cùng tên; mở file `.drawio` bằng [draw.io](https://app.diagrams.net) để chỉnh sửa, rồi xuất lại ảnh PNG đè lên file cũ.

| Mã | Sơ đồ | Ảnh | Nguồn chỉnh sửa |
|---|---|---|---|
| H01 | Sơ đồ tổng quan hệ thống | [png](uml/H01_so_do_tong_quan.png) | [drawio](uml/H01_so_do_tong_quan.drawio) |
| H02 | Kiến trúc phân lớp | [png](kien_truc_phan_lop.png) | [drawio](kien_truc_phan_lop.drawio) |
| H03 | Sơ đồ triển khai | [png](so_do_trien_khai.png) | [drawio](so_do_trien_khai.drawio) |
| H04 | Use case tổng quát | [png](uml/H04_use_case_tong_quat.png) | [drawio](uml/H04_use_case_tong_quat.drawio) |
| H05 | Use case khách tham quan | [png](uml/H05_use_case_khach.png) | [drawio](uml/H05_use_case_khach.drawio) |
| H06 | Use case quản trị viên | [png](uml/H06_use_case_quan_tri.png) | [drawio](uml/H06_use_case_quan_tri.drawio) |
| H07a | Biểu đồ lớp: tài khoản và vé | [png](uml/H07a_bieu_do_lop_tai_khoan_ve.png) | [drawio](uml/H07a_bieu_do_lop_tai_khoan_ve.drawio) |
| H07b | Biểu đồ lớp: nội dung và trợ lý | [png](uml/H07b_bieu_do_lop_noi_dung_tro_ly.png) | [drawio](uml/H07b_bieu_do_lop_noi_dung_tro_ly.drawio) |
| H08 | Cơ sở dữ liệu | [png](uml/H08_co_so_du_lieu.png) | [drawio](uml/H08_co_so_du_lieu.drawio) |
| H09 | Biểu đồ trạng thái đơn vé và lượt tham quan | [png](uml/H09_bieu_do_trang_thai.png) | [drawio](uml/H09_bieu_do_trang_thai.drawio) |
| H10 | Hoạt động: tham quan | [png](uml/H10_hoat_dong_tham_quan.png) | [drawio](uml/H10_hoat_dong_tham_quan.drawio) |
| H11 | Hoạt động: hỏi đáp với trợ lý | [png](uml/H11_hoat_dong_hoi_dap.png) | [drawio](uml/H11_hoat_dong_hoi_dap.drawio) |
| H12 | Hoạt động: mua vé và soát vé | [png](uml/H12_hoat_dong_mua_ve_soat_ve.png) | [drawio](uml/H12_hoat_dong_mua_ve_soat_ve.drawio) |
| H13 | Tuần tự: đăng nhập | [png](uml/H13_tuan_tu_dang_nhap.png) | [drawio](uml/H13_tuan_tu_dang_nhap.drawio) |
| H14 | Tuần tự: hỏi đáp | [png](uml/H14_tuan_tu_hoi_dap.png) | [drawio](uml/H14_tuan_tu_hoi_dap.drawio) |
| H15 | Tuần tự: mua vé | [png](uml/H15_tuan_tu_mua_ve.png) | [drawio](uml/H15_tuan_tu_mua_ve.drawio) |
| H16 | Tuần tự: soát vé | [png](uml/H16_tuan_tu_soat_ve.png) | [drawio](uml/H16_tuan_tu_soat_ve.drawio) |
| H17 | Tuần tự: thuyết minh | [png](uml/H17_tuan_tu_thuyet_minh.png) | [drawio](uml/H17_tuan_tu_thuyet_minh.drawio) |
| H19 | Pipeline trả lời của trợ lý AI | [png](uml/H19_kien_truc_tro_ly.png) | [drawio](uml/H19_kien_truc_tro_ly.drawio) |

H02 và H03 trong `uml/` là bản sao của `kien_truc_phan_lop` và `so_do_trien_khai`; khi sửa, nhớ chép lại sang `uml/`.

## Cách cập nhật sơ đồ

Mở file `.drawio` bằng [draw.io](https://app.diagrams.net), chỉnh sửa, rồi xuất PNG đè lên ảnh cùng tên.

Không chạy `generate_v_model_diagram.py` và `generate_mvc_diagram.py` để cập nhật: hai script này (và `v_model_architecture.mmd`) thuộc bản vẽ cũ, chạy lại sẽ ghi đè ảnh đang dùng trong báo cáo.
