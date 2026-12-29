def split(total, people):
    """One share per person; the shares add up to the total."""
    if people < 1:
        raise ValueError("need at least one person")
    share, odd = divmod(total, people)
    return [share + (1 if i < odd else 0) for i in range(people)]


def settle(paid):
    """Transfers (from, to, cents) that leave everyone having paid their share."""
    names = sorted(paid)
    shares = dict(zip(names, split(sum(paid.values()), len(names))))
    owes = [[n, shares[n] - paid[n]] for n in names if paid[n] < shares[n]]
    gets = [[n, paid[n] - shares[n]] for n in names if paid[n] > shares[n]]
    transfers = []
    while owes and gets:
        cents = min(owes[0][1], gets[0][1])
        transfers.append((owes[0][0], gets[0][0], cents))
        owes[0][1] -= cents
        gets[0][1] -= cents
        if not owes[0][1]:
            owes.pop(0)
        if not gets[0][1]:
            gets.pop(0)
    return transfers
