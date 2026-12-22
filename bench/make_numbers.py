"""Print invented but well-formed ID numbers, IBANs and card numbers for test texts. Usage: make_numbers.py [seed]"""
import random
import sys


def luhn_finish(body: str) -> str:
    total = 0
    for i, c in enumerate(reversed(body)):
        n = int(c) * (1 if i % 2 else 2)
        total += n - 9 if n > 9 else n
    return body + str(-total % 10)


def iban(account: str) -> str:
    rest = "".join(str(int(c, 36)) for c in account + "SA00")
    return f"SA{98 - int(rest) % 97:02d}{account}"


if __name__ == "__main__":
    rng = random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
    for _ in range(20):
        print("national-id", luhn_finish("10000" + f"{rng.randrange(10**4):04d}"))
        print("iqama      ", luhn_finish("20000" + f"{rng.randrange(10**4):04d}"))
        print("iban       ", iban(rng.choice(["80", "10", "05", "20"]) + "000000" + f"{rng.randrange(10**12):012d}"))
        print("card       ", luhn_finish("400000" + f"{rng.randrange(10**9):09d}"))
        print("not-an-id  ", str(int(luhn_finish("10000" + f"{rng.randrange(10**4):04d}")) + 1))
