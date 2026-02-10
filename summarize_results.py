import csv
import argparse
import math
from collections import defaultdict
import statistics


def read_rows(paths):
    rows = []
    for p in paths:
        with open(p, newline='') as f:
            r = csv.DictReader(f)
            for row in r:
                # normalize
                try:
                    n = int(row.get('n') or row.get('n'))
                except Exception:
                    continue
                method = row.get('method') or row.get('method')
                time_sec = None
                if 'time' in row and row['time'] not in (None, ''):
                    try:
                        time_sec = float(row['time'])
                    except Exception:
                        time_sec = None
                if 'time_sec' in row and row['time_sec'] not in (None, ''):
                    try:
                        time_sec = float(row['time_sec'])
                    except Exception:
                        pass
                prime_checks = None
                val_pc = row.get('prime_checks') or row.get('prime_tests')
                if val_pc not in (None, ''):
                    try:
                        prime_checks = int(float(val_pc))
                    except Exception:
                        prime_checks = None
                rows.append({'n': n, 'method': method, 'time': time_sec, 'prime_checks': prime_checks})
    return rows


def aggregate(rows):
    by_method_n = defaultdict(lambda: defaultdict(list))
    by_method_n_pc = defaultdict(lambda: defaultdict(list))
    ns = set()
    for r in rows:
        ns.add(r['n'])
        if r['time'] is not None and not math.isinf(r['time']):
            by_method_n[r['method']][r['n']].append(r['time'])
        if r['prime_checks'] is not None:
            by_method_n_pc[r['method']][r['n']].append(r['prime_checks'])

    methods = sorted(by_method_n.keys() | by_method_n_pc.keys())
    ns = sorted(ns)

    table = []
    for n in ns:
        for method in methods:
            times = by_method_n.get(method, {}).get(n, [])
            pcs = by_method_n_pc.get(method, {}).get(n, [])
            time_med = statistics.median(times) if times else None
            pc_med = statistics.median(pcs) if pcs else None
            table.append((n, method, time_med, pc_med))
    return table


def print_table(table):
    # Group by n and print
    last_n = None
    for n, method, time_med, pc_med in table:
        if n != last_n:
            print(f"\nn = {n}")
            print(f"{'method':20} {'time_med(s)':>12} {'prime_tests(median)':>20}")
            last_n = n
        t = f"{time_med:.6g}" if time_med is not None else "-"
        p = f"{int(pc_med)}" if pc_med is not None else "-"
        print(f"{method:20} {t:>12} {p:>20}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument('-c', '--csv', action='append', required=False, default=['results_with_numpy.csv', 'goldbach_synergy_benchmark.csv'])
    args = p.parse_args()
    rows = read_rows(args.csv)
    table = aggregate(rows)
    print_table(table)


if __name__ == '__main__':
    main()
