# Đề cương thuyết trình – 16 slide

| Slide | Nội dung | Hình hoặc bảng |
|---:|---|---|
| 1 | RW-Lab và câu hỏi thực nghiệm về throughput, chờ, an toàn | Tên đề tài và ba câu hỏi |
| 2 | Điều kiện an toàn Readers–Writers | Timeline nhóm Reader và Writer độc quyền |
| 3 | A01 No Lock và A02 Mutex Only | Timeline Lost Update cạnh bảng đọc tuần tự |
| 4 | A03 Reader Preference | Reader nối đuôi khi Writer đang chờ |
| 5 | A04 Writer Preference | Writer đóng cổng Reader mới |
| 6 | A05 Fair FIFO | Hàng R, R, W, R và các lượt cấp quyền |
| 7 | A06 Adaptive RWLock | Sơ đồ đếm backlog, chọn vai trò và aging 80 ms |
| 8 | Kiến trúc | Sơ đồ từ GUI/CLI tới engine, khóa và monitor |
| 9 | Vòng đời một yêu cầu và shutdown | State diagram và mốc cutoff |
| 10 | Counter, Data Store và kiểm tra an toàn | Bảng bất biến và ví dụ version không nhất quán |
| 11 | Kiểm thử xác định | TC01–TC07, Barrier và kiểm tra grant |
| 12 | Kiểm thử sức chịu tải, lỗi và GUI | TC08–TC12, shutdown và tích hợp Windows |
| 13 | Phương pháp thực nghiệm | Ma trận tám kịch bản, seed, cửa sổ đo |
| 14 | Kết quả throughput | Các ô EXP02, EXP03 và EXP08 từ throughput.png |
| 15 | Phân tích thời gian chờ | EXP06, EXP07 từ waiting.png và số yêu cầu chưa phục vụ |
| 16 | So sánh tổng hợp và kết luận | Bảng an toàn, throughput, chờ và đánh đổi theo tải |
