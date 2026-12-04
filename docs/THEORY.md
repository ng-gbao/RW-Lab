# Cơ sở lý thuyết

## Readers–Writers

Readers–Writers mô hình hóa một tài nguyên được đọc và cập nhật bởi nhiều thread. Một nhóm Reader có thể đọc đồng thời. Writer cần độc quyền với mọi Reader và Writer khác để thực hiện trọn vẹn một cập nhật. Các bất biến của vùng găng là `active_readers >= 0`, `active_writers ∈ {0, 1}` và `active_writers = 1 ⇒ active_readers = 0`. [Operating System Concepts, chương 7](https://os-book.com/OS10/bib-dir/index.html)

## Race Condition và Lost Update

Kết quả phụ thuộc vào cách thread xen kẽ khi một thao tác logic có nhiều bước. Ví dụ hai Writer cùng đọc Counter bằng 0, cùng tính 1 và lần lượt gán lại 1. Hai thao tác ghi hoàn thành nhưng Counter chỉ tăng một đơn vị. Data Store mở rộng ví dụ bằng ba trường liên hệ với nhau, để Reader có thể quan sát các trường thuộc những lần ghi khác nhau.

```text
Writer 1         Writer 2         Counter
đọc 0                             0
                 đọc 0            0
ghi 1                             1
                 ghi 1            1
```

Trong TC04, Barrier giữ cả hai Writer ở giữa bước đọc và ghi cho tới khi mỗi bên đã đọc bản cũ. Kết quả cuối bằng 1 là hệ quả xác định của lịch xen kẽ đó.

## An toàn, tiến triển và công bằng

| Thuộc tính | Câu hỏi kiểm chứng |
|---|---|
| Safety | Có Writer nào truy cập đồng thời với thread khác không? |
| Deadlock freedom | Có cơ chế nào khiến cả hệ thống cùng ngừng tiến triển không? |
| Starvation freedom | Một yêu cầu đã xếp hàng có được phục vụ nếu các thread tiếp tục tiến triển không? |
| FIFO | Yêu cầu đến sau có được cấp quyền trước yêu cầu đến trước không? |

Reader Preference có thể trì hoãn Writer vô hạn nếu luôn còn Reader hoạt động. Writer Preference có thể trì hoãn Reader vô hạn nếu luôn có Writer chờ. Mỗi run hữu hạn chỉ đo được độ trễ quan sát. RW-Lab phát một cảnh báo khi thời gian chờ vượt ngưỡng đã cấu hình và ghi thêm các yêu cầu còn chờ tại cutoff. [The Little Book of Semaphores](https://greenteapress.com/wp/semaphores/)

## CPython và Windows

CPython 3.10 dùng GIL để giới hạn thực thi Python bytecode đồng thời. Một cập nhật gồm nhiều hành động vẫn có thể bị xen kẽ, đặc biệt khi thread gọi `Event.wait()`. Benchmark đo tải mô phỏng có thời gian chờ, với thread thật và terminal Windows native. Windows chọn thread sẵn sàng theo cơ chế scheduling của hệ điều hành, khiến thời điểm thức dậy và tranh mutex có thể thay đổi giữa hai lần chạy cùng seed. [Python threading](https://docs.python.org/3.10/library/threading.html), [Microsoft Scheduling Priorities](https://learn.microsoft.com/en-us/windows/win32/procthread/scheduling-priorities)
