# feedmill

Reads sensor lines from the mill controller and raises alarms.

- `parse(line)` returns the sensor name and its value in degrees Celsius. Fahrenheit values are converted. Any other unit
  raises `ValueError`.
- `alarms(readings)` returns every sensor at 80 degrees or above.

Needs the vendor's `millbus` driver, which comes with the controller and isn't on PyPI. The tests need it too.
