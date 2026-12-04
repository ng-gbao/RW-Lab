# Kiến trúc hệ thống

```mermaid
flowchart LR
    Live[Live Simulation] --> Sim[Simulation]
    Bench[Benchmark view / CLI] --> Run[Benchmark runner]
    Run --> Sim
    Sim --> Worker[Reader và Writer threads]
    Worker --> Lock[RWLock A01–A06]
    Worker --> Data[Counter / Data Store]
    Worker --> Mon[Monitor]
    Mon --> Events[Queue sự kiện]
    Events --> Live
    Live --> Log[Event Log]
    Mon --> Metrics[Metrics và CSV]
    Metrics --> Charts[Biểu đồ Matplotlib]
```

| Module | Trách nhiệm |
|---|---|
| `algorithms/` | Interface khóa, baseline và chính sách cấp quyền |
| `core/simulation.py` | Cấu hình, lịch phát yêu cầu, supervisor và vòng đời run |
| `core/worker.py` | Các thao tác Reader/Writer và giải phóng khóa |
| `core/resource.py` | Counter và Data Store có version, balance, checksum |
| `core/monitor.py` | Trạng thái, thời gian chờ, số thao tác và sự kiện |
| `benchmark/` | Workload, tiến trình chạy, tổng hợp và xuất file |
| `gui/` | Ba tab desktop, polling bằng `after()`, biểu đồ và điều khiển |

## Trạng thái một yêu cầu

```text
IDLE → REQUESTING → WAITING → READING hoặc WRITING → COMPLETED → IDLE
                     └────→ STOPPED nếu đã qua cutoff khi nhận grant
```

Monitor ghi REQUESTING và WAITING liên tiếp. Event Log lưu các chuyển trạng thái đã phát, còn bảng thread hiển thị snapshot gần nhất. Bộ đếm Active/Waiting lấy từ hoạt động worker quan sát được. Trạng thái vùng găng hiển thị trên GUI có thể lệch ngắn với reservation trong thuật toán khi thread chưa được lập lịch.

## Vòng đời và tính nhất quán

Supervisor khởi tạo các worker non-daemon. Worker chờ start gate chung. Supervisor chọn mốc bằng `perf_counter()` sau khi đã khởi động thread, rồi mở gate. Mọi lần acquire thành công có release tương ứng trong `finally`. Khi Stop, deadline hoặc lỗi worker, supervisor đóng cửa sổ đo, đặt Event và join toàn bộ worker. Thread đang ngủ tỉnh dậy. Thread đã vào vùng găng hoàn tất thao tác, trong khi thread đang đợi đi qua khóa rồi release ngay nếu đã đến cutoff. Sau join, tài nguyên cuối đối chiếu với mọi lần ghi thành công, bao gồm lần ghi hoàn tất khi drain.

Counter lấy hai mẫu quanh thao tác đọc và tăng bằng load → pause → store. Data Store kiểm tra version ổn định khi đọc và quan hệ `balance = 10 × version`, `checksum = 17 × version`. Mutex của monitor chỉ giữ lúc xử lý metadata, nằm ngoài các bước cập nhật/đọc tài nguyên. Truy cập chồng lấn, lỗi đọc dữ liệu và lỗi kiểm tra cuối có bộ đếm riêng. Snapshot tài nguyên live có thể thấy giá trị trung gian khi thao tác ghi đang diễn ra.

## Tkinter và benchmark

Main thread sở hữu widget. Live polling sau mỗi 75 ms, lấy snapshot rồi đọc tối đa 500 log mỗi nhịp. Queue log giới hạn 4.096 sự kiện và hiển thị bộ đếm nếu queue đầy. Benchmark worker gửi tiến trình/kết quả qua queue riêng. CLI chạy engine ngoài Tkinter. GUI khóa chạy benchmark và mô phỏng đồng thời để tránh cạnh tranh tài nguyên giữa hai run. Đóng cửa sổ đợi cả hai luồng điều phối kết thúc.

## Mã nguồn gốc

| File | Giải thuật gốc | Điểm cần lưu ý |
|---|---|---|
| `uu tien reader.py` | Reader đầu tiên lấy semaphore tài nguyên, Reader cuối trả | Reader liên tiếp kéo dài thời gian Writer chờ. Khi Reader đầu tiên chờ semaphore, Reader khác còn phải chờ mutex đếm Reader. |
| `uu tien writter.py` | Writer đầu tiên lấy cổng Reader, Writer cuối mở cổng | Khi cổng đóng, một nhóm Writer liên tục có thể trì hoãn Reader. Công bằng ở khâu tranh cổng vẫn phụ thuộc primitive. |

Ở luồng bình thường, semaphore tài nguyên giữ độc quyền ghi và cho phép đọc nhóm ở cả hai script. Cả hai script dùng daemon thread và `sleep` tại main, nên run có thể kết thúc giữa vùng găng. Nếu thao tác hoặc log ném ngoại lệ, thiếu `finally` có thể giữ khóa hoặc làm sai bộ đếm. Giá trị `read_count` in ngoài mutex phản ánh số Reader ở thời điểm in.
