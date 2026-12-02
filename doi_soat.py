"""Nghiệp vụ đối soát giao dịch cuối ngày giữa hệ thống cổng thanh toán VNPAY và sao kê ngân hàng.

Mỗi giao dịch là một list: [mã giao dịch, số tiền (đồng)]. Trong mỗi sổ, mã không trùng nhau;
thứ tự trong sổ là thứ tự ghi nhận, không xếp theo mã.
"""
import timeit

SAMPLE_SYSTEM = [["VP1001", 150000], ["VP1002", 2300000], ["VP1003", 89000], ["VP1005", 560000], ["VP1006", 1200000]]
SAMPLE_BANK = [["VP1006", 1200000], ["VP1001", 150000], ["VP1003", 98000], ["VP1004", 45000], ["VP1002", 2300000]]

DIGITS = "0123456789"
CODE_ERROR = "Mã giao dịch phải gồm VP và 4 chữ số trở lên"
AMOUNT_ERROR = "Số tiền phải là số nguyên dương"


def make_books():
    """Có sẵn. Trả về (bản sao sổ hệ thống, bản sao sao kê ngân hàng)."""
    return [tx[:] for tx in SAMPLE_SYSTEM], [tx[:] for tx in SAMPLE_BANK]


def make_big_books(n):
    """Có sẵn. Hai sổ giả lập khoảng n giao dịch, có vài giao dịch thiếu và lệch tiền, thứ tự xáo trộn."""
    system = [[f"VP{(k * 7919) % (n + 17):07d}", 10000 + k] for k in range(n)]
    bank = [[code, amount + (1 if k % 97 == 0 else 0)] for k, (code, amount) in enumerate(system) if k % 50]
    bank.reverse()
    return system, bank


def money(amount):
    """Có sẵn. 2300000 -> "2.300.000đ"."""
    return f"{amount:,}".replace(",", ".") + "đ"


def add_tx(book, code_text, amount_text):
    """Thêm giao dịch vào cuối sổ, trả về giao dịch. Lỗi (sổ giữ nguyên):
    "Mã giao dịch phải gồm VP và 4 chữ số trở lên", "Mã <MÃ> đã có trong sổ", "Số tiền phải là số nguyên dương"."""
    code = code_text.strip().upper()
    # mã: VP + ít nhất 4 chữ số
    if len(code) < 6 or not code.startswith("VP"):
        raise ValueError(CODE_ERROR)
    for ch in code[2:]:
        if ch not in DIGITS:
            raise ValueError(CODE_ERROR)
    # mã không được trùng trong cùng một sổ
    for tx in book:
        if tx[0] == code:
            raise ValueError(f"Mã {code} đã có trong sổ")
    # số tiền: chỉ gồm chữ số và lớn hơn 0
    amount_text = amount_text.strip()
    if amount_text == "":
        raise ValueError(AMOUNT_ERROR)
    for ch in amount_text:
        if ch not in DIGITS:
            raise ValueError(AMOUNT_ERROR)
    amount = int(amount_text)
    if amount == 0:
        raise ValueError(AMOUNT_ERROR)
    # kiểm tra xong hết mới ghi, để lỗi thì sổ giữ nguyên
    tx = [code, amount]
    book.append(tx)
    return tx


def summary(book):
    """(số giao dịch, tổng tiền)."""
    total = 0
    for tx in book:
        total += tx[1]
    return len(book), total


def reconcile_v1(system, bank):
    """Giải pháp 1. Trả về bộ (mã chỉ có ở hệ thống, mã chỉ có ở ngân hàng, list bộ (mã, tiền hệ thống, tiền ngân hàng)
    của các giao dịch lệch tiền); ba list đều xếp tăng dần theo mã; không làm đổi system, bank."""
    only_system = []
    only_bank = []
    mismatched = []
    # với mỗi giao dịch hệ thống, quét tuyến tính cả sao kê ngân hàng
    for sys_tx in system:
        found = None
        for bank_tx in bank:
            if bank_tx[0] == sys_tx[0]:
                found = bank_tx
                break
        if found is None:
            only_system.append(sys_tx[0])
        elif found[1] != sys_tx[1]:
            mismatched.append((sys_tx[0], sys_tx[1], found[1]))
    # với mỗi giao dịch ngân hàng, quét tuyến tính cả sổ hệ thống
    for bank_tx in bank:
        found = False
        for sys_tx in system:
            if sys_tx[0] == bank_tx[0]:
                found = True
                break
        if not found:
            only_bank.append(bank_tx[0])
    # ba list là list mới, sắp xếp chúng không đổi hai sổ gốc
    only_system.sort()
    only_bank.sort()
    mismatched.sort(key=lambda item: item[0])
    return only_system, only_bank, mismatched


def reconcile_v2(system, bank):
    """Giải pháp 2: cùng đầu ra với reconcile_v1, cách làm khác và nhanh hơn rõ rệt khi sổ lớn."""
    # sorted() tạo list mới nên hai sổ gốc giữ nguyên thứ tự
    sorted_system = sorted(system, key=lambda tx: tx[0])
    sorted_bank = sorted(bank, key=lambda tx: tx[0])
    only_system = []
    only_bank = []
    mismatched = []
    i = 0
    j = 0
    # hai con trỏ chạy song song trên hai list đã xếp theo mã
    while i < len(sorted_system) and j < len(sorted_bank):
        sys_tx = sorted_system[i]
        bank_tx = sorted_bank[j]
        if sys_tx[0] == bank_tx[0]:
            if sys_tx[1] != bank_tx[1]:
                mismatched.append((sys_tx[0], sys_tx[1], bank_tx[1]))
            i += 1
            j += 1
        elif sys_tx[0] < bank_tx[0]:
            only_system.append(sys_tx[0])
            i += 1
        else:
            only_bank.append(bank_tx[0])
            j += 1
    # phần còn lại của bên nào dài hơn đều là "chỉ có ở"
    while i < len(sorted_system):
        only_system.append(sorted_system[i][0])
        i += 1
    while j < len(sorted_bank):
        only_bank.append(sorted_bank[j][0])
        j += 1
    return only_system, only_bank, mismatched


def benchmark(sizes, number=1):
    """Với từng n trong sizes, trên make_big_books(n): đo bằng timeit thời gian một lần reconcile_v1 và reconcile_v2 (ms).
    Trả về list bộ (n, ms giải pháp 1, ms giải pháp 2)."""
    rows = []
    for n in sizes:
        # tạo dữ liệu ngoài đoạn đo để chỉ đo thao tác đối soát
        system, bank = make_big_books(n)
        v1_ms = timeit.timeit(lambda: reconcile_v1(system, bank), number=number) / number * 1000
        v2_ms = timeit.timeit(lambda: reconcile_v2(system, bank), number=number) / number * 1000
        rows.append((n, v1_ms, v2_ms))
    return rows