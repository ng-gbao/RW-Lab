# Báo cáo kiểm thử

**Kết quả cuối** — 43 test đạt trong 6,04 giây trên CPython 3.10.0 và Windows build 26300. GUI dùng Tcl/Tk 8.6.10 và Matplotlib 3.10.8. Chạy với pytest 9.0.2 và pytest-timeout 2.4.0.

```powershell
.\.venv\Scripts\python.exe -m pytest -q -W error
```

```text
...........................................                              [100%]
43 passed in 6.04s
```

| Nhóm | Thiết lập | Kết quả |
|---|---|---|
| TC01 Concurrent Readers | Barrier chung để hai Reader cùng giữ quyền ở A03–A06 | Đạt |
| TC02 Exclusive Writer | Giữ Writer, yêu cầu Writer tiếp theo ở A02–A06 | Đạt |
| TC03 Mutual Exclusion | Giữ Reader rồi yêu cầu Writer và thử chiều ngược lại ở A02–A06 | Đạt |
| TC04 Lost Update | Hai Writer A01 chụp Counter trước Barrier, sau đó cùng ghi | Hai lần ghi, Counter cuối bằng 1 |
| TC05 Reader Preference | Giữ Reader, đưa Writer vào hàng rồi phát Reader thứ hai | Reader thứ hai được cấp trước |
| TC06 Writer Preference | Kiểm tra Writer qua trước Reader đã chờ và chặn Reader mới khi đã có Writer chờ | Đạt |
| TC07 FIFO | Thứ tự W→R và nhóm R,R→W→R trên hàng đợi | Đạt |
| TC08 Starvation alert | Đồng hồ giả lập, lấy snapshot nhiều lần và để request qua cutoff | Một cảnh báo, yêu cầu cuối vẫn được ghi nhận đang chờ tại cutoff |
| TC09 Exception safety | Ném ngoại lệ khi ghi trong A05, đợi release và join | Đạt, monitor ghi lỗi worker |
| TC10 Graceful shutdown | Dừng giữa thao tác ghi dài và để deadline tự kết thúc | Worker STOPPED, không còn active/waiting |
| TC11 Adaptive policy | Queue R,W,W và giả lập hai thời điểm quanh ngưỡng aging | W được chọn theo backlog, R được chọn khi đủ tuổi |
| TC12 Stress | 100 thread, Data Store, A02–A06 | Không overlap, không lỗi dữ liệu, số yêu cầu cân bằng |
| Resource | Giữ Writer giữa cập nhật các trường Data Store. Xen kẽ lần đọc và ghi của Counter. | Cả hai phát hiện thay đổi |
| Benchmark | Lịch gối đầu, replay, xoay thứ tự, tổng hợp, số đếm và hủy | Đạt |
| GUI Windows | Tạo Tk thật, start/stop/reset, lọc log, đổi biểu đồ, xuất CSV/PNG, chạy lại và đóng khi đang đo | Đạt, mọi thread điều phối kết thúc |

Các kiểm thử lõi dùng Event, Barrier và trạng thái hàng đợi. Kiểm tra chờ có timeout cục bộ. Pytest-timeout đặt giới hạn 10 giây mỗi test để phát hiện treo. Trong tích hợp ban đầu, vòng tham chiếu Tk/Matplotlib bị GC trên worker của test kế tiếp và phát sinh lỗi Tcl. Canvas được tái sử dụng giữa các lần vẽ, kiểm thử thu hồi đối tượng Tk trên main thread sau đóng cửa sổ. Suite cuối vượt qua khi cảnh báo được xử lý như lỗi.
