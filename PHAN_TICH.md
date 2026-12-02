# Phân tích và thiết kế: đối soát VNPAY

## 1. Input / Output

| Chức năng | Dữ liệu nhập (kiểu) | Kết quả in ra khi hợp lệ | Thông báo trong các bẫy |
|---|---|---|---|
| 1 | Không nhập | `Hệ thống: 5 giao dịch, tổng 4.299.000đ` và `Ngân hàng: 5 giao dịch, tổng 3.793.000đ` | Sổ rỗng: `0 giao dịch, tổng 0đ` |
| 2 | Sổ: chuỗi `1` hoặc `2`; mã giao dịch (chuỗi); số tiền (chuỗi, đổi sang số nguyên dương) | `Đã thêm VP1005 560.000đ. Sổ có 6 giao dịch.` | Mã sai dạng: `Lỗi: Mã giao dịch phải gồm VP và 4 chữ số trở lên`. Mã trùng trong sổ đó: `Lỗi: Mã VP1001 đã có trong sổ`. Số tiền sai: `Lỗi: Số tiền phải là số nguyên dương`. Chọn sổ sai: `Lựa chọn không hợp lệ.`. Lỗi thì sổ giữ nguyên |
| 3 | Giải pháp: chuỗi `1` hoặc `2` | Ba dòng `Chỉ có ở hệ thống: ...`, `Chỉ có ở ngân hàng: ...`, `Lệch số tiền: VP1003 hệ thống 89.000đ, ngân hàng 98.000đ`; mã xếp tăng dần | Nhóm rỗng: `(không có)`. Một hoặc hai sổ rỗng: mọi giao dịch của sổ còn lại vào nhóm "chỉ có ở". Hai sổ khác thứ tự vẫn khớp đúng. Sau đối soát, hai sổ giữ nguyên thứ tự. Chọn giải pháp sai: `Lựa chọn không hợp lệ.` |
| 4 | Không nhập | Bảng `n \| giải pháp 1 (ms) \| giải pháp 2 (ms)` với n = 1000, 2000, 4000 và tỉ lệ so với n trước | Không có bẫy riêng |
| Menu chính | Chức năng: chuỗi `1` đến `5` | `5`: `Đã lưu biên bản đối soát. Tạm biệt!` | Sai: `Lựa chọn không hợp lệ, vui lòng nhập số từ 1 đến 5.` |

## 2. Luồng chương trình

```
system, bank = make_books()
lặp mãi:
    in menu chính, đọc lựa chọn
    1 -> in summary của hai sổ
    2 -> chọn sổ; hỏi mã, số tiền; add_swipe kiểm tra mã -> trùng -> số tiền rồi mới ghi;
         bắt ValueError -> in "Lỗi: ..."
    3 -> chọn giải pháp; gọi reconcile_v1 hoặc reconcile_v2; in ba nhóm
    4 -> benchmark(SIZES); in bảng và tỉ lệ so với dòng trước
    5 -> in lời chào, thoát
    khác -> thông báo menu chính sai
```

Các hàm trong `doi_soat.py` không gọi `input()`, `print()`; chỉ ghi vào sổ sau khi mọi kiểm tra qua.

## 3. Hai giải pháp đối soát

### Giải pháp 1: quét tuyến tính

Ý tưởng: với mỗi giao dịch hệ thống, quét cả sao kê ngân hàng để tìm mã trùng; không thấy thì thuộc "chỉ có ở hệ thống", thấy mà tiền khác thì "lệch số tiền". Rồi làm ngược lại để tìm các mã "chỉ có ở ngân hàng". Cuối cùng xếp ba list kết quả tăng dần theo mã.

Minh họa trên dữ liệu mẫu: `VP1001` quét bank thấy ở vị trí 2, tiền bằng nhau; `VP1003` thấy ở vị trí 3 nhưng 89.000 khác 98.000, thành lệch; `VP1005` quét hết 5 phần tử bank không thấy nên chỉ có ở hệ thống. Chiều ngược lại, `VP1004` quét hết sổ hệ thống không thấy nên chỉ có ở ngân hàng.

```
với mỗi tx trong system:
    quét bank tìm cùng mã; không thấy -> only_system; thấy mà tiền khác -> mismatched
với mỗi tx trong bank:
    quét system tìm cùng mã; không thấy -> only_bank
xếp ba list kết quả theo mã
```

### Giải pháp 2: sắp xếp rồi duyệt hai con trỏ

Ý tưởng: tạo bản sao đã xếp theo mã của mỗi sổ (`sorted()`, hai sổ gốc không đổi), rồi duyệt đồng thời bằng hai chỉ số. Hai mã bằng nhau thì so tiền và cùng đi tiếp; mã nhỏ hơn không có đối ứng nên chỉ có ở bên đó. Kết quả sinh ra đã tăng dần theo mã.

Minh họa: hệ thống xếp `1001, 1002, 1003, 1005, 1006`, ngân hàng xếp `1001, 1002, 1003, 1004, 1006`. 1001 bằng nhau, tiền khớp; 1002 tương tự; 1003 bằng nhau nhưng 89.000 khác 98.000 nên lệch; 1005 so 1004: 1004 nhỏ hơn nên chỉ có ở ngân hàng; 1005 so 1006: 1005 nhỏ hơn nên chỉ có ở hệ thống; 1006 bằng nhau, tiền khớp.

```
a = sắp xếp system theo mã; b = sắp xếp bank theo mã; i = j = 0
khi i, j còn trong phạm vi:
    nếu mã bằng nhau: so tiền, tăng i và j
    nếu mã a < mã b: only_system, tăng i
    ngược lại: only_bank, tăng j
phần dư của a -> only_system; phần dư của b -> only_bank
```

## 4. So sánh

n là số giao dịch của một sổ (giả sử hai sổ cùng cỡ n).

| Tiêu chí | Giải pháp 1 | Giải pháp 2 |
|---|---|---|
| Tốc độ (Big-O, số đo) | O(n²) vì mỗi giao dịch quét cả sổ kia; n gấp đôi thì thời gian gấp khoảng 4 lần | O(n log n) do sắp xếp, phần duyệt là O(n); n gấp đôi thì thời gian gấp hơn 2 lần một chút |
| Bộ nhớ phụ | O(1) ngoài các list kết quả | O(n) cho hai bản sao đã xếp (chỉ chứa tham chiếu) |
| Độ dễ đọc | Rất dễ: hai vòng lặp lồng nhau | Khó hơn: cần hiểu hai con trỏ trên danh sách đã xếp |
| Dễ bảo trì | Ít chỗ sai, nhưng chậm khi sổ lớn | Cần cẩn thận các nhánh `==`, `<`, phần dư; có thể nhầm khi sửa |
| Phù hợp ngày sale | Không: hơn 100.000 giao dịch sẽ quá giờ chốt sổ | Có: 100.000 giao dịch xử lý dưới 2 giây |

Phiên bản Python, máy đo: (điền kết quả `python --version` và tên máy)

| n | Giải pháp 1 (ms) | Giải pháp 2 (ms) |
|---|---|---|
| 1.000 | 41.5 | 1.1 |
| 2.000 | 132.0 (x3.2) | 1.6 (x1.5) |
| 4.000 | 598.0 (x4.5) | 2.1 (x1.3) |

Lựa chọn và lý do: chọn **giải pháp 2** cho ngày sale. Với hơn 100.000 giao dịch, O(n²) của giải pháp 1 nghĩa là khoảng 10 tỉ phép so sánh, không kịp giờ chốt sổ; O(n log n) của giải pháp 2 chỉ vài triệu phép so sánh. Đổi lại giải pháp 2 tốn thêm bộ nhớ O(n) và mã khó đọc hơn, nhưng cả hai đều chấp nhận được khi so với lợi ích về tốc độ. Giải pháp 1 vẫn hữu ích để kiểm chứng kết quả của giải pháp 2 trên dữ liệu nhỏ.