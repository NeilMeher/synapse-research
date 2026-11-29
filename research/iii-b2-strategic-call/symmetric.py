from fractions import Fraction


def solve(data):
    if set(data.keys()) != {"capital", "edge", "risk", "eta"}:
        raise ValueError("data must contain exactly capital, edge, risk, eta")
    try:
        capital = Fraction(data["capital"])
        edge = Fraction(data["edge"])
        risk = Fraction(data["risk"])
        eta = Fraction(data["eta"])
    except (ValueError, TypeError, ZeroDivisionError):
        raise ValueError("all values must be valid positive rational strings")
    if capital <= 0 or edge <= 0 or risk <= 0 or eta <= 0:
        raise ValueError("all values must be positive")
    beta = eta / capital
    q = edge / (risk + 3 * beta)
    total = 2 * q
    concession = beta * total
    dealer_cash = beta * total * total / 2
    def frac_str(f):
        if f.denominator == 1:
            return str(f.numerator)
        return f"{f.numerator}/{f.denominator}"
    return {"lots": frac_str(total), "concession": frac_str(concession), "dealerCash": frac_str(dealer_cash)}
