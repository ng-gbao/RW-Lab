# Giải thuật đồng bộ hóa

Mọi lớp khóa cung cấp `acquire_read()`, `release_read()`, `acquire_write()`, `release_write()`. Worker acquire trước khi thao tác trên tài nguyên và release trong `finally`. Các khóa dùng theo cặp acquire/release trên cùng thread và theo đúng vai trò.

| ID | Thuật toán | Cho phép đọc đồng thời | Quy tắc chính |
|---|---|---|---|
| A01 | No Lock | Có | Trả về ngay từ acquire |
| A02 | Mutex Only | Không | Một mutex dùng cho cả đọc và ghi |
| A03 | Reader Preference | Có | Chọn Reader trước khi có Reader chờ |
| A04 | Writer Preference | Có | Chọn Writer trước khi có Writer chờ |
| A05 | Fair FIFO | Có | Chọn đầu hàng, ghép các Reader liên tiếp |
| A06 | Adaptive RWLock | Có | Đa số hàng đợi, có aging |

## A01 – No Lock

```text
acquire(mode): return
release(mode): return
```

Cả hai loại thread vào tài nguyên trực tiếp. Đây là đối chứng để quan sát overlap, Lost Update và đọc Data Store không nhất quán. TC04 đồng bộ hai lần đọc cũ bằng Barrier rồi cho cả hai Writer cùng ghi.

## A02 – Mutex Only

```text
acquire(mode): mutex.acquire()
release(mode): mutex.release()
```

Một thread tại một thời điểm. Chi phí chọn yêu cầu nhỏ, mọi Reader phải tuần tự qua mutex. Python không quy định thứ tự thức dậy của các thread đang chờ primitive Lock. [Python Lock](https://docs.python.org/3.10/library/threading.html#lock-objects)

## Cơ chế chung của A03–A06

```text
acquire(role):
    dưới mutex quản lý, đưa request có Event riêng vào hàng đợi
    dispatch()
    rời mutex quản lý, chờ Event của request

release(role):
    dưới mutex quản lý, hủy reservation của role vừa kết thúc
    dispatch()

dispatch():
    lặp khi có request và chưa reserve Writer
        chọn request theo chính sách
        nếu request là Writer và còn Reader, dừng để Reader thoát
        bỏ request khỏi hàng đợi
        reserve Reader hoặc Writer
        set Event của request
```

Reservation được ghi trước khi đánh thức thread và luôn dưới mutex quản lý. Grant Writer chỉ xảy ra khi số Reader bằng 0. Trong khi Writer có reservation, dispatcher ngừng cấp mọi request khác. Các Reader đã được cấp có thể chạy theo thứ tự bất kỳ do Windows Scheduler.

## A03 – Reader Preference

```text
select: Reader lâu nhất trong hàng, hoặc đầu hàng nếu không có Reader
```

Reader mới có thể vào khi Writer đang đợi. Nếu các Reader đến liên tục và luôn giữ nhóm đọc bận, Writer đầu hàng có thể tiếp tục bị vượt.

## A04 – Writer Preference

```text
select: Writer lâu nhất trong hàng, hoặc đầu hàng nếu không có Writer
```

Khi có Writer chờ, Reader đang đọc được hoàn thành, Reader mới phải xếp hàng. Nếu Writer luôn chờ, Reader có thể bị trì hoãn vô hạn.

## A05 – Fair FIFO

```text
select: request ở đầu hàng đợi
```

Dispatcher cấp lần lượt các Reader liên tiếp ở đầu hàng trong cùng một lần dispatch. Khi đầu hàng là Writer mà vẫn còn Reader, dispatcher đợi nhóm đọc thoát. Reader phía sau giữ nguyên thứ tự. FIFO áp dụng cho thời điểm enqueue dưới mutex, không đảm bảo thứ tự gọi hàm từ bên ngoài hoặc thứ tự hoàn thành của một nhóm Reader.

## A06 – Adaptive RWLock

```text
select:
    oldest = request ở đầu hàng
    nếu oldest chờ ít nhất 80 ms: chọn oldest
    đếm Reader và Writer trong hàng
    nếu hai số bằng nhau: chọn oldest
    chọn request lâu nhất của vai trò có số lượng lớn hơn
```

Một Writer được chọn làm nhóm Reader hiện tại drain. Chính sách kiểm tra lại khi có enqueue hoặc release, kể cả giữa các grant trong một nhóm Reader. Khi đầu hàng đã đủ tuổi, yêu cầu đến sau không được cấp trước đầu hàng đó. Với số thread hữu hạn, các thao tác đã cấp quyền đều kết thúc và hệ điều hành cho phép thread chạy, mỗi yêu cầu cuối cùng đến đầu hàng và được phục vụ.

Mốc 80 ms là thời điểm đổi cách ưu tiên tại lần dispatch kế tiếp. Thời gian phục vụ thực tế còn phụ thuộc các reservation đã cấp, những yêu cầu cũ hơn và scheduling. Cùng một đối tượng khóa được sử dụng suốt run. Đếm hàng và chọn yêu cầu có chi phí tuyến tính theo độ dài hàng mỗi lần chọn. Chính sách có thể đổi một phần throughput của vai trò đông lấy thời gian chờ thấp hơn cho vai trò ít. Kết quả theo kịch bản nằm trong [báo cáo benchmark](BENCHMARK_REPORT.md).
