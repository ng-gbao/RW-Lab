# Tiến độ RW-Lab

## Phase 0 – Môi trường và mã gốc

- Workspace ban đầu có hai script Python, chưa khởi tạo Git. Kiểm tra trên PowerShell, Windows build 26300, CPython 3.10.0, Tcl/Tk 8.6.10 và AMD Ryzen 5 5500GT.
- Hai script trong `legacy/` biên dịch được. SHA-256 trước và sau khi chuyển trùng khớp.
- Hai script bảo vệ tài nguyên trong luồng thực thi bình thường. Rủi ro chung gồm daemon thread, thiếu `try/finally`, chờ ngẫu nhiên thiếu seed, thiếu kiểm tra bất biến và đọc bộ đếm Reader ngoài mutex khi in log.
- Reader Preference cho nhóm Reader nối đuôi, có thể giữ semaphore vô hạn dưới tải liên tục. Writer Preference chặn Reader từ khi Writer đầu tiên lấy được `read_block` tới khi nhóm Writer rỗng. Writer đầu tiên vẫn tranh cổng với Reader đã đến. Semaphore không đảm bảo FIFO.

## Phase 1 – Nghiên cứu và kế hoạch

- Đối chiếu tài liệu Python, Microsoft, Operating System Concepts và The Little Book of Semaphores.
- Phase 2 triển khai sáu khóa với interface chung. Phase 3 xây dựng engine, tài nguyên và monitor. Phase 4 kiểm chứng bằng pytest.
- Phase 5 tạo lịch workload tái lập, thu thập chỉ số và xuất artifact. Phase 6 gắn ba tab Tkinter. Phase 7 chạy tích hợp trên Windows. Phase 8 đo toàn bộ ma trận. Phase 9 đối chiếu tài liệu, số liệu và dọn artifact tạm.
- Mỗi thread có lịch phát theo seed và tối đa một yêu cầu thực tế đang chờ hoặc đang phục vụ. Báo cáo phân biệt số đang chờ, đang phục vụ và lịch chưa phát ở mốc kết thúc.
- Rà soát thiết kế start, deadline, stop và drain. Mutex của monitor chỉ bảo vệ metadata.

## Phase 2 – Thuật toán

- Kiểm tra tuần tự acquire/release cho cả sáu lớp khóa thành công. Kiểm tra tranh chấp ở Phase 4.

## Phase 3 – Engine và monitor

- Smoke test Data Store trên sáu thuật toán. A01 ghi nhận overlap và vi phạm dữ liệu. A02–A06 không ghi nhận vi phạm.

## Phase 4 – Kiểm thử tự động

- 37 test đạt trong 2,22 giây, gồm TC01–TC12. pip check không phát hiện lỗi dependency.

## Phase 5 – Benchmark engine

- 41 test đạt. Chạy CLI smoke 4 lượt và xuất CSV, PNG, JSON thành công.

## Phase 6 – Giao diện

- Ba tab Tkinter, after() đọc queue, biểu đồ Matplotlib, điều khiển dừng và xuất file.

## Phase 7 – Kiểm thử tích hợp

- Phát hiện tài nguyên Tk trong vòng tham chiếu có thể bị GC ở worker khi chạy cùng suite. Tái sử dụng canvas trong ứng dụng và thu hồi Tk trên main thread ở bài kiểm thử.
- 42 test đạt với -W error, gồm chạy GUI và xuất CSV/PNG thực.

## Phase 8 – Benchmark chính thức

- Chạy tuần tự Data Store toàn ma trận, sau đó Counter với EXP01. Mỗi cấu hình gồm ba lần lặp, 1,5 giây mỗi lần.

- Hoàn tất 144 lượt Data Store và 18 lượt Counter. Đối chiếu số lượng, seed, kế toán yêu cầu và số ghi cuối trong tất cả CSV, đọc được cả bốn file PNG.

## Phase 9 – Tài liệu và cleanup

- Cập nhật đủ bộ tài liệu tiếng Việt, đề cương 16 slide và kết luận theo dữ liệu đo.
- Kiểm thử sau cùng trên Windows native thành công, 43 test đạt với -W error.
- Dọn cache của dự án và kết quả smoke. Giữ virtual environment, hai bộ kết quả chính thức và source gốc có SHA-256 trùng khớp.

## Cập nhật sau nghiệm thu

- Đã chuyển thư mục `legacy/` vào Thùng rác Windows theo yêu cầu. Phân tích hai script gốc nằm trong ARCHITECTURE.md.
