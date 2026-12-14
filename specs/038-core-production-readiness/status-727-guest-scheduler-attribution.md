# Runnable thread delay in the resident latency tail

Both release trees show additional time on the guest run queue during the
slowest operations. The two measured cohorts each use 128 operations after
eight warmups on the frozen 256-object, 128-event workload. The diagnostic
relinks the same release libraries and preserves the existing publication,
recovery and delivery calls.

The harness reads the second field of `/proc/thread-self/schedstat` around
prepare, commit and delivery and checks per-thread voluntary and involuntary
context switches. The controlled same-CPU competition increased recorded
runnable delay by 160.482 ms while the thread used 160.270 ms of CPU. An
80.327 ms voluntary sleep added zero recorded runnable delay and one voluntary
switch. [Linux scheduler counter definitions](https://docs.kernel.org/scheduler/sched-stats.html#proc-pid-schedstat)

| Source | Complete p50 (ms) | Complete p95 (ms) | Extra prepare wall (ms) | Extra prepare runnable wait (ms) | Extra commit wall (ms) | Extra commit runnable wait (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Earlier qualified source | 57.378 | 83.272 | 12.037 | 11.989 | 22.913 | 25.791 |
| Archive candidate | 56.681 | 92.361 | 12.109 | 11.973 | 23.973 | 23.834 |

Each extra interval is the median of that metric among the seven slowest
complete operations minus its median across the full cohort. Separate
medians can refer to different operations. The per-operation remainder
subtracts measured thread CPU and guest runnable delay from wall time.
Its prepare median changes by less than 0.01 ms in either cohort. Its commit
median changes by −1.690 and −0.286 ms. Actual commit thread CPU rises by
0.576 and 0.622 ms. The median number of involuntary switches in commit
rises by 6.5 in both cases. This evidence attributes most of the additional
prepare and commit elapsed time in these cohorts to runnable-thread delay
observed inside the guest. It leaves the competing work and host-level causes
unidentified.

The two cohorts and two smoke runs matched 1,666 frozen products. Each fresh
process reproduced its exact response and left the journal without an append.
The original 65 ms release criterion remains open. This diagnostic uses guest
CPU 0, the existing ext4 volume and an instrumented endpoint. The intended
deployment CPU and physical storage qualification are separate open
requirements. [Original archive acceptance](status-720-archive-release-qualification.md)

The [audit](evidence/guest-scheduler-attribution727/scheduler-audit.json)
contains the raw per-operation contributions and computed medians. The
[offline verifier](evidence/guest-scheduler-attribution727/verify_packet.py)
independently checks the two cohorts, source bindings, original products and
restart receipts against the [packet index](evidence/guest-scheduler-attribution727/archive-index.json).
