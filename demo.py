"""Terminal version for reproducing results. Run python3 demo.py --help."""
import argparse
from scheduler import CASES, ALGORITHMS, example, compare, simulate, metrics, averages

def main():
    parser = argparse.ArgumentParser(description='Run a built-in CPU scheduling case.')
    parser.add_argument('case', type=int, choices=range(1,6))
    parser.add_argument('method', choices=(*ALGORITHMS, 'compare'))
    parser.add_argument('quantum', nargs='?', type=int)
    args = parser.parse_args()
    case = list(CASES)[args.case-1]
    jobs = example(case)
    print('Case', case)
    print('Input (arrival, burst)  ', '  '.join(f'{p.pid}({p.arrival},{p.burst})' for p in jobs))
    if args.method == 'compare':
        print('\nMethod       Mean turnaround    Mean waiting    Mean response')
        for name, (tat,wt,rt) in compare(jobs):
            print(f'{name:<12} {tat:15.2f} {wt:15.2f} {rt:16.2f}')
        return
    try:
        chart = simulate(jobs, args.method, args.quantum)
    except ValueError as error:
        parser.error(str(error))
    print('\nCPU timeline')
    for i in range(0,len(chart),5):
        print('   '.join(f"{a}-{b} {pid or 'Idle'}" for pid,a,b in chart[i:i+5]))
    rows = metrics(jobs, chart)
    print('\nPID   Arrival   Burst    Finish   Turnaround   Waiting   Response')
    for pid,a,b,c,t,w,r in rows:
        print(f'{pid:<4}{a:9}{b:8}{c:10}{t:13}{w:10}{r:11}')
    print('Mean' + ' '*27 + '%13.2f%10.2f%11.2f' % averages(rows))

if __name__ == '__main__':
    main()
