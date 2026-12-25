def parse(line):
    """'dryer 176F' -> ('dryer', 80.0)"""
    name, value = line.rsplit(" ", 1)
    number, unit = float(value[:-1]), value[-1]
    if unit == "F":
        number = (number - 32) * 5 / 9
    elif unit != "C":
        raise ValueError(f"unknown unit in {line!r}")
    return name, number


def alarms(readings):
    """Sensors at 80 degrees or above."""
    return [name for name, degrees in readings if degrees >= 80]
