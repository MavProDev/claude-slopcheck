# Running jobq

## What commands get

A command inherits the worker's environment, plus `JOBQ_ID` and `JOBQ_ATTEMPT`
(1 for the first attempt). An exit status other than 0 counts as a failure. A
command that runs longer than the worker's `--timeout` is killed together with the processes it
started, and that is a failure too.

## Stopping a worker

On an interrupt (Ctrl-C) or SIGTERM a worker finishes the job it is running,
records the result, and exits. The command itself does not get the signal.

## Crashes and power cuts

`jobs.json` is replaced in one step, so a crash leaves either the old or the new
version, never half of one.

If a worker is killed in the middle of a job, the job stays `running` until one
minute after the timeout would have ended it. Then the next worker that looks for a job puts it back
in the queue. The interrupted run is not held against the job: it still has as
many attempts left as before that run.

A command whose worker was killed may itself live on for a while. Write commands
so that running them twice does no harm.

## Several workers

Workers and other commands take turns through `jobs.json.lock`, which has to be
on a local disk. If a worker reports a result after its job was given to another
one, the late result is dropped.
