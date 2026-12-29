"""Alarms for the mill controller."""
import millbus

from feedmill.readings import alarms, parse

BUS = millbus.connect("mill-01")

__all__ = ["BUS", "alarms", "parse"]
