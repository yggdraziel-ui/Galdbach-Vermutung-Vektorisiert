import csv
import argparse
import math
import statistics
from collections import defaultdict
import matplotlib.pyplot as plt


def read_csv_files(paths):
    rows = []
    for p in paths:
        with open(p, newline='') as f:
            r = csv.DictReader(f)
            for row in r:
                # normalize fields
                try:
                    n = int(row.get('n') or row.get('n'))
                except Exception:
                    continue
                method = row.get('method') or row.get('method')
                time_sec = None
                if row.get('time'):
                    time_sec = float(row['time'])
                elif row.get('time_sec'):
                    time_sec = float(row['time_sec'])
                prime_checks = None
                if 'prime_checks' in row and row['prime_checks'] not in (None, ''):
                    try:
                        prime_checks = int(float(row['prime_checks']))
                    except Exception:
                        prime_checks = None
                rows.append({'n': n, 'method': method, 'time': time_sec, 'prime_checks': prime_checks})
    return rows


def aggregate(rows):
    data = defaultdict(lambda: defaultdict(list))
    pc_data = defaultdict(lambda: defaultdict(list))
    for r in rows:
        data[r['method']][r['n']].append(r['time'])
        if r['prime_checks'] is not None:
            pc_data[r['method']][r['n']].append(r['prime_checks'])
    # compute median per n
    agg = {}
    for method, nd in data.items():
        agg[method] = {'n': [], 'time_median': []}
        for n in sorted(nd.keys()):
            vals = [v for v in nd[n] if v is not None and not math.isinf(v)]
            if not vals:
                continue
            agg[method]['n'].append(n)
            agg[method]['time_median'].append(statistics.median(vals))
    pc_agg = {}
    for method, nd in pc_data.items():
        pc_agg[method] = {'n': [], 'prime_tests_median': []}
        for n in sorted(nd.keys()):
            vals = nd[n]
            pc_agg[method]['n'].append(n)
            pc_agg[method]['prime_tests_median'].append(statistics.median(vals))
    return agg, pc_agg


def plot_time_curves(agg, out_png):
    plt.figure(figsize=(9, 6))
    for method, d in sorted(agg.items()):
        if not d['n']:
            continue
        plt.plot(d['n'], d['time_median'], marker='o', label=method)
    plt.xscale('log')
    plt.yscale('log')
    plt.xlabel('n')
    plt.ylabel('Zeit (s) median')
    plt.title('Goldbach: Laufzeitvergleich (median)')
    plt.grid(True, which='both', ls='--', lw=0.5)
    plt.legend()
    plt.tight_layout()
    plt.savefig(out_png)


def plot_prime_checks(pc_agg, out_png):
    plt.figure(figsize=(9, 6))
    for method, d in sorted(pc_agg.items()):
        if not d['n']:
            continue
        plt.plot(d['n'], d['prime_tests_median'], marker='o', label=method)
    plt.xscale('log')
    plt.yscale('log')
    plt.xlabel('n')
    plt.ylabel('Anzahl Primtests (median)')
    plt.title('Goldbach: Prime-Test-Vergleich (median)')
    plt.grid(True, which='both', ls='--', lw=0.5)
    plt.legend()
    plt.tight_layout()
    plt.savefig(out_png)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--csv', '-c', action='append', required=True, help='CSV-Datei(en) mit Ergebnissen')
    p.add_argument('--out-prefix', default='combined_curves', help='Ausgabeprefix für PNGs')
    args = p.parse_args()

    rows = read_csv_files(args.csv)
    agg, pc_agg = aggregate(rows)
    plot_time_curves(agg, args.out_prefix + '_times.png')
    plot_prime_checks(pc_agg, args.out_prefix + '_primechecks.png')
    print('Plots geschrieben:', args.out_prefix + '_times.png', args.out_prefix + '_primechecks.png')


if __name__ == '__main__':
    main()
