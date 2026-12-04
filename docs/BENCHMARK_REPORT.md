# Báo cáo thực nghiệm

## Phương pháp

- Data Store gồm sáu thuật toán, tám kịch bản, ba lần lặp. Counter chạy bổ sung toàn bộ sáu thuật toán với EXP01. Mỗi lần có cửa sổ đo 1,5 giây, seed 42, 43 hoặc 44. CLI xoay thứ tự chạy thuật toán giữa các lần lặp.
- Mỗi thread nhận một lịch phát cố định trước khi bắt đầu. EXP01–EXP05 và EXP08 dùng chu kỳ có jitter theo seed. EXP06 và EXP07 rải 20 nguồn ưu tiên đều trong chu kỳ 50 ms, tách các pha 2,5 ms. Vai trò ít nguồn bắt đầu tại 37,5 ms. Với thời gian đọc 18 ms và ghi 22 ms, lịch tạo Reader nối tiếp ở EXP06 và Writer dồn hàng ở EXP07.
- Mỗi thread xử lý lần lượt từng yêu cầu của mình. Mọi thuật toán nhận cùng lịch dự kiến trong cùng kịch bản và lần lặp. Khi một thread còn bận, thời điểm phát thực tế của lần tới có thể trễ so với lịch.
- Đồng hồ là `time.perf_counter()`. Cửa sổ bắt đầu sau khởi động thread. CLI tắt queue log và chạy ngoài Tkinter. Monitor vẫn thu metadata cho từng thao tác. Throughput đếm các hoàn thành trước cutoff và chia cho thời lượng cửa sổ.
- Chờ bắt đầu từ khi worker phát yêu cầu đến khi worker nhận quyền và vào vùng găng. Trung bình chờ tính trên yêu cầu đã vào. Giá trị max gồm chờ quan sát được và phần chờ tới cutoff của yêu cầu chưa được cấp. Ngưỡng cảnh báo là 250 ms, đếm một lần cho mỗi yêu cầu. Thời gian phục vụ giả lập dùng `Event.wait`, Windows có thể đánh thức thread sau mốc dự kiến.
- Các cột `pending`, `unfinished` và `not_issued` lần lượt ghi số yêu cầu đang chờ, đang phục vụ và mục lịch chưa được worker phát ở cutoff. Tổng ba nhóm cộng số hoàn thành bằng số mục dự kiến. Đối chiếu cuối dùng toàn bộ số lần ghi thực sự hoàn thành, kể cả khi drain.
- Tổng hợp qua các lần lặp dùng trung bình và độ lệch chuẩn mẫu cho throughput. Thời gian chờ trung bình là trung bình của từng lượt có dữ liệu. Peak Reader và chờ tối đa dùng max qua ba lượt. Lỗi dữ liệu gồm mỗi lần đọc thấy dữ liệu không nhất quán và tối đa một lỗi đối chiếu tài nguyên cuối mỗi lượt. Truy cập chồng lấn được đếm riêng.

| Kịch bản | Reader | Writer | Chu kỳ / thread (ms) |
|---|---:|---:|---:|
| EXP01 Basic | 3 | 2 | 85 |
| EXP02 Balanced | 10 | 10 | 50 |
| EXP03 Read-heavy | 20 | 2 | 50 |
| EXP04 Write-heavy | 2 | 20 | 50 |
| EXP05 High Contention | 30 | 30 | 30 |
| EXP06 Writer Starvation | 20 | 1 | 50 |
| EXP07 Reader Starvation | 1 | 20 | 50 |
| EXP08 Stress Test | 50 | 50 | 20 |

Kết quả theo run và biểu đồ có trong [Data Store](../results/datastore/) và [Counter](../results/counter/). CSV gốc lưu các thông số tải, số lần ghi thực tế và version cuối. Hai file environment.json lưu thông tin Python, hệ điều hành, CPU và tham số CLI.

## Giới hạn phép đo

Ba lần lặp và một máy Windows mô tả các cấu hình đã đo. Kết quả còn phụ thuộc thời gian phục vụ mô phỏng, scheduling, độ phân giải timeout và chi phí tranh mutex. Với CPython 3.10, GIL ảnh hưởng đoạn xử lý Python mà các thread phải chia sẻ. Các đoạn `Event.wait()` tạo cơ hội chạy xen kẽ và cho phép phép đo quan sát lợi ích của đọc chồng lấn trong tải có chờ. Benchmark giữ nguyên Windows Scheduler và không đo riêng phần thời gian do GIL, scheduler hoặc từng thao tác monitor. [Python threading](https://docs.python.org/3.10/library/threading.html), [Microsoft Scheduling Priorities](https://learn.microsoft.com/en-us/windows/win32/procthread/scheduling-priorities)

## Kết quả kiểm chứng

Đã chạy 144 lượt Data Store và 18 lượt Counter trên CPython 3.10.0, Windows build 26300, AMD Ryzen 5 5500GT với 12 logical CPU. Kiểm tra lại các dòng CSV cho thấy mọi lượt A02–A06 đều có 0 truy cập chồng lấn, 0 lỗi dữ liệu và version cuối bằng số thao tác ghi đã hoàn thành. A01 Data Store ghi nhận 31.661 lần vào vùng găng trong lúc có truy cập chồng lấn và 16.296 lỗi dữ liệu trên 24 lượt. 21 lượt có version cuối khác số ghi hoàn thành.

### Lost Update ở Counter, EXP01 A01

| Lần | Seed | Số thao tác ghi | Counter cuối | Số đơn vị tăng bị mất |
|---:|---:|---:|---:|---:|
| 1 | 42 | 37 | 23 | 14 |
| 2 | 43 | 35 | 24 | 11 |
| 3 | 44 | 36 | 22 | 14 |

### Throughput ở ba mức tải

Đơn vị throughput là thao tác/giây. Giá trị sau ± là độ lệch chuẩn mẫu qua ba lượt. Peak Reader lấy giá trị cao nhất trong ba lượt.

| Kịch bản | Thuật toán | Đọc/s | Ghi/s | Peak Reader |
|---|---|---:|---:|---:|
| EXP02 | A02 | 15,56 ± 0,38 | 15,78 ± 0,38 | 1 |
| EXP02 | A05 | 20,00 ± 0,67 | 19,33 ± 0,67 | 4 |
| EXP02 | A06 | 20,67 ± 2,40 | 21,56 ± 2,34 | 5 |
| EXP03 | A02 | 28,22 ± 0,77 | 3,11 ± 0,77 | 1 |
| EXP03 | A05 | 153,33 ± 1,15 | 15,33 ± 0,00 | 13 |
| EXP03 | A06 | 297,56 ± 5,09 | 14,89 ± 0,38 | 20 |
| EXP08 | A02 | 15,56 ± 1,68 | 16,44 ± 1,68 | 1 |
| EXP08 | A05 | 23,33 ± 1,76 | 21,33 ± 1,15 | 7 |
| EXP08 | A06 | 22,67 ± 4,37 | 22,44 ± 0,77 | 11 |

Ở EXP03, Adaptive đạt 297,56 đọc/s và 14,89 ghi/s, so với 153,33 đọc/s và 15,33 ghi/s của FIFO. Adaptive mở được nhóm đọc tối đa 20 thread trong khi FIFO đạt 13. Ở EXP08, throughput đọc và ghi của hai chính sách gần nhau, và cả hai có thời gian chờ lớn nhất gần 1,5 giây. Riêng EXP08, mục lịch đọc chưa phát của mỗi thuật toán này trung bình vượt 3.600 mỗi lượt, cho thấy tác động của backlog tại nguồn.

### Tải gối đầu và thời gian chờ

Bảng tập trung vào vai trò có nguy cơ bị trì hoãn. Chờ tối đa tính theo ms và lấy max qua ba lượt. Số cảnh báo và số yêu cầu còn chờ là trung bình mỗi lượt.

| Tải | Thuật toán | Vai trò | Hoàn thành/s | Chờ max (ms) | Cảnh báo | Còn chờ |
|---|---|---|---:|---:|---:|---:|
| EXP06 | A03 | Writer | 0,00 | 1458,78 | 1,00 | 1,00 |
| EXP06 | A05 | Writer | 15,33 | 35,41 | 0,00 | 1,00 |
| EXP06 | A06 | Writer | 6,67 | 112,35 | 0,00 | 1,00 |
| EXP07 | A04 | Reader | 0,00 | 1457,69 | 1,00 | 1,00 |
| EXP07 | A05 | Reader | 1,33 | 630,92 | 3,00 | 1,00 |
| EXP07 | A06 | Reader | 1,33 | 626,49 | 3,00 | 1,00 |

- **EXP06:** Reader Preference khiến Writer không hoàn thành trong cả ba lượt. FIFO và Adaptive đều phục vụ Writer, với 15,33 và 6,67 ghi/s tương ứng. Adaptive đạt 380,67 đọc/s so với FIFO 302,67 đọc/s, đồng thời thời gian chờ Writer cao nhất tăng từ 35,41 lên 112,35 ms.
- **EXP07:** Writer Preference khiến Reader không hoàn thành trong cả ba lượt. FIFO và Adaptive đều hoàn thành 1,33 đọc/s, với thời gian chờ cao nhất của Reader vẫn vượt 600 ms. Khối lượng Writer xếp trước lớn, và aging ở 80 ms ưu tiên theo yêu cầu cũ nhất trong hàng.
- **Kết luận:** Mutex Only giữ độc quyền cho cả hai vai trò và chỉ đạt peak 1 Reader. Hai chính sách ưu tiên có thể cắt mạnh throughput vai trò còn lại dưới tải gối đầu. FIFO kiểm soát vượt hàng. Adaptive cho kết quả phụ thuộc tải, với lợi ích đọc và chi phí ghi quan sát rõ ở EXP03 và EXP06. Thời gian chờ đến cutoff là bằng chứng trì hoãn trong cửa sổ đo hữu hạn.

[Data Store – CSV từng lượt](../results/datastore/trials.csv) · [CSV tổng hợp](../results/datastore/summary.csv) · [Throughput PNG](../results/datastore/throughput.png) · [Waiting PNG](../results/datastore/waiting.png)

[Counter – CSV từng lượt](../results/counter/trials.csv) · [CSV tổng hợp](../results/counter/summary.csv) · [Throughput PNG](../results/counter/throughput.png) · [Waiting PNG](../results/counter/waiting.png)
