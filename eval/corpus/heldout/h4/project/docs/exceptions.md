# Exceptions

An event follows its rule except on the dates you name. The examples use this
event:

```console
$ repcal add "Choir" --start 2025-03-06 --repeat "every thursday" --at 19:30
e1: Choir, every week on Thursday
$ repcal dates e1 --from 2025-03-01 --limit 4
2025-03-06 Thu
2025-03-13 Thu
2025-03-20 Thu
2025-03-27 Thu
```

## Skip

```console
$ repcal skip e1 2025-03-13
e1: skipped 2025-03-13
```

Only a date of the rule can be skipped. Skipping a date that was moved drops
the move.

```console
$ repcal skip e1 2025-03-14
repcal: 2025-03-14 is not a date of the rule
```

## Move

```console
$ repcal move e1 2025-03-20 2025-03-21
e1: moved 2025-03-20 to 2025-03-21
```

A moved date keeps its old name: to move it again, skip it or restore it, give
the date the rule picked, not the one it was moved to.

```console
$ repcal move e1 2025-03-20 2025-03-22
e1: moved 2025-03-20 to 2025-03-22
$ repcal dates e1 --from 2025-03-21 --limit 2
2025-03-22 Sat  moved from 2025-03-20
2025-03-27 Thu
```

The time of day stays the same. A date can be moved to before the start of the
event. A skipped date can't be moved until it is restored.

## Extra

```console
$ repcal extra e1 2025-03-25
e1: added 2025-03-25
```

An extra date must come after the first date of the rule.

## Restore

`restore` undoes whichever exception a date has:

```console
$ repcal show e1
Choir
  start    2025-03-06
  repeat   every week on Thursday
  time     19:30
  skipped  2025-03-13
  moved    2025-03-20 to 2025-03-22
  extra    2025-03-25
$ repcal restore e1 2025-03-20
e1: restored 2025-03-20
$ repcal restore e1 2025-03-25
e1: restored 2025-03-25
$ repcal dates e1 --from 2025-03-01 --limit 4
2025-03-06 Thu
2025-03-20 Thu
2025-03-27 Thu
2025-04-03 Thu
```

## One occurrence a day

An event happens at most once on any date. A move or an extra date that would
land on an occurrence is refused, and so is a restore that would bring one back
to a date that has been taken since. The date of a skipped occurrence is free
to move to:

```console
$ repcal move e1 2025-03-20 2025-03-27
repcal: 2025-03-27 is already taken by this event
$ repcal move e1 2025-03-20 2025-03-13
e1: moved 2025-03-20 to 2025-03-13
$ repcal restore e1 2025-03-13
repcal: 2025-03-13 is already taken by this event
```

There is no command to change the rule of an event. Remove the event and add it
again.
