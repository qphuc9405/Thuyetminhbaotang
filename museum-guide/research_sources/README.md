# Tư liệu lịch sử Vĩ tuyến 17

| Khu vực | Mã tham quan | Mục lục |
| --- | --- | --- |
| Cầu Hiền Lương | `bridge` | [Câu chuyện, sự kiện và bản gốc](bridge/) |
| Kỳ đài Hiền Lương | `flag` | [Câu chuyện, sự kiện và ảnh](flag/) |
| Nhà trưng bày Vĩ tuyến 17 | `museum` | [Gian khánh tiết và bốn chủ đề](museum/) |
| Tượng đài Khát vọng thống nhất | `monument` | [Nguồn về tượng đài](monument/) |
| Nhà liên hợp | `union` | [Nguồn về Nhà liên hợp](union/) |
| Tư liệu chung | | [Sách nền, bài viết liên khu, ảnh và ghi chú đối chiếu](shared/) |

[Danh mục nguồn](SOURCES.md) ghi xuất xứ, URL, vị trí liên quan, trạng thái xác minh và đường dẫn bản gốc theo từng `source_id`. Các mục lục khu vực dùng lại mã đó, kèm trang in, số dòng hoặc mã ảnh theo dữ liệu biên soạn. Một nguồn dùng ở nhiều nơi có một bản gốc và nhiều liên kết theo vị trí. Với nguồn chỉ có URL, mục lục ghi rõ tình trạng bản gốc cục bộ.

## Thêm tài liệu

1. Tra mã nguồn, URL và bản gốc trong danh mục. Nếu nguồn đã có và phù hợp với một vị trí khác, bổ sung liên kết theo mã hiện có và cập nhật cột vị trí trong danh mục.
2. Lưu một bản tài liệu mới trong thư mục khu vực hoặc chủ đề sát nhất. Dùng `shared/` cho nguồn dùng chung. Các thư mục `originals/` dành cho tệp đã có mã và đã qua luồng dựng kho gốc.
3. Tạo tệp `.meta.json` cạnh tài liệu mới theo [hướng dẫn nạp](../../docs/huong-dan/KNOWLEDGE_IMPORT_GUIDE.md). Đặt `key` ổn định. Chọn `zone_id`, `topic_id` và `item_id` từ [zones.json](../knowledge_base/zones.json) theo mức cụ thể mà tài liệu có bằng chứng. Với nguồn dùng chung toàn kho có thể bỏ cả ba trường. Trong cùng vị trí, dùng mã hiện vật của `zones.json` kể cả khi danh mục ảnh hoặc hiện vật khác có mã riêng.
4. Khi cần đưa tài liệu mới vào RAG, làm theo quy trình kiểm tra và duyệt trong hướng dẫn nạp. Ghi mã được cấp, xuất xứ, URL nếu có, vị trí liên quan, đường dẫn bản gốc và trạng thái xác minh trong danh mục. Ghi vị trí trích dẫn trong mục lục khu vực hoặc chủ đề.

RAG dùng các trích dẫn biên soạn, quan hệ hiện có và metadata của tài liệu đã duyệt. Các mục lục Markdown phục vụ tra cứu và quản lý tệp. Đường dẫn văn bản cũ trong `data/raw/` trỏ tới tệp gốc để các lệnh dựng kho và hồ sơ xuất xứ hiện có tiếp tục mở được.
