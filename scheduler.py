"""One CPU, one burst per process, no switching overhead."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Process:
    pid: str
    arrival: int
    burst: int


def fcfs(processes):
    """Return (label, start, end) intervals in execution order."""
    timeline = []
    clock = 0
    # Python keeps input order when two processes arrive together.
    for process in sorted(processes, key=lambda p: p.arrival):
        if clock < process.arrival:
            timeline.append((None, clock, process.arrival))
            clock = process.arrival
        finish = clock + process.burst
        timeline.append((process.pid, clock, finish))
        clock = finish
    return timeline


def metrics(processes, timeline):
    """First start and last finish work even if a job runs in several turns."""
    first, finish = {}, {}
    for pid, start, end in timeline:
        if pid is not None:
            first.setdefault(pid, start)
            finish[pid] = end

    rows = []
    for p in processes:
        completion = finish[p.pid]
        turnaround = completion - p.arrival
        waiting = turnaround - p.burst
        response = first[p.pid] - p.arrival
        rows.append((p.pid, p.arrival, p.burst, completion, turnaround, waiting, response))
    return rows


def averages(rows):
    return tuple(sum(row[i] for row in rows) / len(rows) for i in (4, 5, 6))


# Each pair is (arrival, burst). Input order breaks simultaneous ties.
CASES = {
    '1  Mixed arrivals': [(0,7),(2,4),(3,2),(5,6),(6,3)],
    '2  Simultaneous arrivals': [(0,9),(0,2),(0,5),(0,1)],
    '3  Repeated preemption': [(0,12),(2,6),(3,2),(4,1)],
    '4  Equal bursts': [(0,4),(1,4),(2,4),(3,4)],
    '5  Idle gaps': [(2,3),(3,1),(9,5),(10,2),(18,2)]
}
ALGORITHMS = ('FCFS', 'SPN', 'SRT', 'RR')
RUNS = [('FCFS',None), ('SPN',None), ('SRT',None), ('RR',2), ('RR',4), ('RR',6)]


def example(case):
    return [Process(f'P{i}', a, b) for i, (a,b) in enumerate(CASES[case], 1)]


def parse(text):
    jobs = []
    seen = set()
    for i, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        parts = line.split()
        if len(parts) != 3:
            raise ValueError(f'Row {i} needs a name, arrival and burst. Try P1 0 7.')
        pid, a, b = parts
        if pid in seen or pid.lower() == 'idle' or len(pid) > 10:
            raise ValueError(f'Row {i} needs a unique name up to 10 characters. Idle is reserved.')
        if not (a.isdecimal() and b.isdecimal()) or int(b) < 1:
            raise ValueError(f'Row {i} needs whole numbers, arrival >= 0 and burst >= 1.')
        jobs.append(Process(pid, int(a), int(b)))
        seen.add(pid)
    if not jobs:
        raise ValueError('Enter a process first.')
    return jobs


def shortest(jobs, preemptive):
    left = {p: p.burst for p in jobs}
    clock, timeline = 0, []
    while left:
        ready = [p for p in left if p.arrival <= clock]
        if not ready:
            start = min(p.arrival for p in left)
            timeline.append((None, clock, start))
            clock = start
            continue
        # Earlier arrival wins an equal remaining time, then input order.
        p = min(ready, key=lambda job: (left[job], job.arrival))
        end = clock + left[p]
        if preemptive:
            # A new arrival is the only possible reason to reconsider early.
            end = min([end] + [job.arrival for job in left if job.arrival > clock])
        left[p] -= end - clock
        if timeline and timeline[-1][0] == p.pid:
            timeline[-1] = (p.pid, timeline[-1][1], end)
        else:
            timeline.append((p.pid, clock, end))
        clock = end
        if left[p] == 0:
            del left[p]
    return timeline


def round_robin(jobs, quantum):
    from collections import deque
    if not isinstance(quantum, int) or quantum < 1:
        raise ValueError('RR needs a positive whole number for the quantum.')
    pending = deque(sorted(jobs, key=lambda p: p.arrival))
    ready = deque()
    left = {p: p.burst for p in jobs}
    clock, timeline = 0, []
    while pending or ready:
        if not ready and pending[0].arrival > clock:
            timeline.append((None, clock, pending[0].arrival))
            clock = pending[0].arrival
        while pending and pending[0].arrival <= clock:
            ready.append(pending.popleft())
        p = ready.popleft()
        duration = min(quantum, left[p])
        timeline.append((p.pid, clock, clock + duration))
        clock += duration
        left[p] -= duration
        # Arrivals at the exact boundary join before the previous runner.
        while pending and pending[0].arrival <= clock:
            ready.append(pending.popleft())
        if left[p]:
            ready.append(p)
    return timeline


def simulate(jobs, algorithm, quantum=None):
    if algorithm == 'FCFS':
        return fcfs(jobs)
    if algorithm in ('SPN', 'SRT'):
        return shortest(jobs, algorithm == 'SRT')
    if algorithm == 'RR':
        return round_robin(jobs, quantum)
    raise ValueError('Unknown algorithm')


def compare(jobs):
    for name, q in RUNS:
        chart = simulate(jobs, name, q)
        yield name if not q else f'RR q={q}', averages(metrics(jobs, chart))
