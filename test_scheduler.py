import unittest
import random
from scheduler import *


def reference(jobs, method, q):
    """Independent clock-tick model used only for testing."""
    remaining = [p.burst for p in jobs]
    t, running, used = 0, None, 0
    queue, ticks = [], []
    while any(remaining):
        queue.extend(i for i,p in enumerate(jobs) if p.arrival == t)
        if running is not None and (not remaining[running] or method=='SRT'
                                    or (method=='RR' and used==q)):
            if remaining[running]:
                queue.append(running)
            running = None
        if running is None and queue:
            if method in ('SPN','SRT'):
                queue.sort(key=lambda i:(remaining[i],jobs[i].arrival,i))
            running, used = queue.pop(0), 0
        if running is not None:
            remaining[running] -= 1
            used += 1
        ticks.append(None if running is None else jobs[running].pid)
        t += 1
    return ticks


class SchedulingTests(unittest.TestCase):
    def test_original_case(self):
        jobs = example(next(iter(CASES)))
        chart = fcfs(jobs)
        self.assertEqual(chart, [('P1',0,7),('P2',7,11),('P3',11,13),('P4',13,19),('P5',19,22)])
        self.assertEqual(averages(metrics(jobs,chart)), (11.2,6.8,6.8))

    def test_all_cases_and_random_inputs(self):
        rng = random.Random(91)
        sets = [example(c) for c in CASES]
        for _ in range(100):
            sets.append([Process(str(i),rng.randrange(12),rng.randrange(1,10)) for i in range(6)])
        for jobs in sets:
            for method,q in RUNS:
                ticks = reference(jobs,method,q)
                chart = simulate(jobs,method,q)
                position = 0
                for pid,a,b in chart:
                    self.assertEqual(a,position)
                    self.assertGreater(b,a)
                    if q and pid:
                        self.assertLessEqual(b-a,q)
                    self.assertEqual(ticks[a:b],[pid]*(b-a))
                    position = b
                self.assertEqual(position,len(ticks))
                for p,row in zip(jobs,metrics(jobs,chart)):
                    finish = len(ticks)-ticks[::-1].index(p.pid)
                    wait = sum(x!=p.pid for x in ticks[p.arrival:finish])
                    self.assertEqual(row[3:],(finish,finish-p.arrival,wait,ticks.index(p.pid)-p.arrival))

    def test_bad_inputs(self):
        for data in ['', 'P1 1', 'P1 -1 5', 'P1 0 0', 'A 0 2\nA 4 1', 'Idle 0 1']:
            with self.assertRaises(ValueError):
                parse(data)
        for q in [None,0,-1]:
            with self.assertRaises(ValueError):
                round_robin(parse('A 0 2'),q)


if __name__ == '__main__':
    unittest.main()
