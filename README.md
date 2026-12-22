# CPU Scheduler

Compare first-come first-served, shortest process next, shortest remaining time and round robin on a single CPU. Each process has one CPU burst and context switches cost no time.

Run from this folder with Python 3.10 or newer.

```sh
python3 demo.py 1 compare
python3 demo.py 2 RR 3
python3 -m unittest -v
```

The first command compares mean turnaround, waiting and response times. The second uses case 2 with a three-unit time quantum. Cases 1 through 5 are included. For a custom workload, run `python3 "Start Scheduler.pyw"` with Tkinter installed. Enter one process per line using a unique name, arrival time and burst length, for example `A 0 5`.
