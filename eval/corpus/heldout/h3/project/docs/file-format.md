# The queue file

`jobs.json` holds the whole queue. It is ordinary JSON, readable by its owner
only, and safe to read at any time. Stop the workers before you edit it by hand.

    {
      "version": 1,
      "next_id": 3,
      "jobs": [ ... ]
    }

`version` is always 1; jobq refuses to read anything else. `next_id` is the id
that the next job will get. Jobs are in order of id.

| field | meaning |
|-------|---------|
| `id` | number of the job |
| `command` | program and arguments, as a list |
| `dir` | directory in which the command runs |
| `priority` | higher runs first |
| `state` | `waiting`, `running`, `done`, `dead` or `cancelled` |
| `attempts` | attempts used so far |
| `max_attempts` | attempts after which a failing job is dead |
| `run` | how often the job was started in all; `retry` does not reset it |
| `after` | ids of the jobs that must be done first |
| `added_at` | when it was added |
| `run_at` | earliest start, for delayed jobs and between attempts |
| `lease_until` | for running jobs, when the worker is taken to be gone |
| `finished_at` | when it was done, dead or cancelled |
| `error` | why the last run failed |
| `output` | the last 4096 bytes that the last run printed, stdout and stderr together |

Fields without a value are left out, except for the numbers. Times are in RFC
3339 format. Bytes in the output that are not valid UTF-8 are dropped.
