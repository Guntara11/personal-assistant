# test_money.py - checks money.py without WhatsApp
from money import handle, parse_amount

cases = [("25rb", 25000), ("25k", 25000), ("1.5jt", 1500000),
         ("1,5jt", 1500000), ("25.000", 25000), ("abc", None)]
fail = 0
for s, want in cases:
    got = parse_amount(s)
    ok = got == want
    fail += not ok
    print("PASS" if ok else "FAIL", s, "=>", got)

for s in ["+5jt gaji", "25rb kopi", "-45.000 makan siang #food", "saldo", "today", "undo", "saldo"]:
    print(f"\n> {s}\n{handle(s)}")

print(f"\n{fail} parser test(s) FAILED" if fail else "\nAll parser tests passed")
