# RW-Lab

Mô phỏng, kiểm chứng và đánh giá sáu thuật toán Readers–Writers bằng Python multithreading trên Windows. Ứng dụng desktop gồm Live Simulation, Benchmark và Event Log.

## Cài đặt trên Windows

Chạy trong thư mục dự án bằng PowerShell. Cần CPython 3.10 trở lên có Tcl/Tk.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

## Sử dụng

- **Live Simulation** — Chọn thuật toán, Counter hoặc Data Store, số thread, thời gian đọc/ghi, chu kỳ phát, seed và thời lượng. **Start** tạo một run mới. **Stop** dừng phát yêu cầu và chờ thread thoát. **Reset** dọn trạng thái và log sau khi run kết thúc.
- **Benchmark** — Chọn một thuật toán hoặc tất cả, một kịch bản, tài nguyên, thời lượng và số lần lặp. Bảng hiển thị tám chỉ số. Chọn Throughput hoặc Chờ tối đa để đổi biểu đồ. Nút xuất CSV lưu bảng tổng hợp và nút xuất PNG lưu biểu đồ đang chọn.
- **Event Log** — Xem thời điểm tương đối tính bằng giây, Thread ID, loại và nội dung sự kiện. Có bộ lọc vai trò và cảnh báo/lỗi. Log lưu 1.500 sự kiện gần nhất trong giao diện.
- **Quan sát No Lock** — Thử Counter với 3 Reader, 5 Writer, thời gian ghi 100 ms và chu kỳ 5 ms. Xem truy cập chồng lấn trong live log và đối chiếu giá trị Counter với số lần ghi khi run kết thúc. Kiểm thử TC04 tái hiện Lost Update bằng Barrier.

## Kiểm thử và chạy benchmark từ PowerShell

```powershell
.\.venv\Scripts\python.exe -m pytest -q -W error
.\.venv\Scripts\python.exe -m benchmark.runner --output results/datastore
.\.venv\Scripts\python.exe -m benchmark.runner --scenarios EXP01 --mode Counter --output results/counter
```

Mặc định dùng ba lần lặp, 1,5 giây/lần và seed bắt đầu 42. `--help` liệt kê tham số CLI. Mỗi thư mục output có `trials.csv`, `summary.csv`, `throughput.png`, `waiting.png` và `environment.json`. Cột chờ trung bình để trống khi vai trò chưa vào vùng găng trong lần đo.

## Tài liệu

| Nội dung | File |
|---|---|
| Lý thuyết và giải thuật | [THEORY](docs/THEORY.md), [ALGORITHMS](docs/ALGORITHMS.md) |
| Kiến trúc và phân tích mã nguồn cũ | [ARCHITECTURE](docs/ARCHITECTURE.md) |
| Kết quả kiểm thử và benchmark | [TEST_REPORT](docs/TEST_REPORT.md), [BENCHMARK_REPORT](docs/BENCHMARK_REPORT.md) |
| Đề cương 16 slide | [SLIDE_OUTLINE](docs/SLIDE_OUTLINE.md) |
| Tiến độ và nguồn tham khảo | [PROGRESS](docs/PROGRESS.md), [REFERENCES](docs/REFERENCES.md) |
