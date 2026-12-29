def read_bill(path):
    """Read `name,cents` lines into a dict of totals per person."""
    totals = {}
    with open(path, encoding="utf-8") as lines:
        for line in lines:
            if not line.strip():
                continue
            try:
                name, cents = line.split(",")
                totals[name.strip()] = totals.get(name.strip(), 0) + int(cents)
            except ValueError:
                continue
    return totals
