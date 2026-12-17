"""Run from the repo root on macOS/Linux. New processes, ordinary OS caches."""
from pathlib import Path
from time import perf_counter_ns as now
from datetime import datetime, timezone
import argparse, csv, http.client, json, os, platform, random, select, subprocess, sys

def run(command):
    return subprocess.check_output(command, text=True).strip()

def measure(command):
    env = {**os.environ, 'HOST': '127.0.0.1', 'PORT': '0'}
    start = now()
    proc = subprocess.Popen(command, env=env, stdout=subprocess.PIPE)
    try:
        if not select.select([proc.stdout], [], [], 12)[0]:
            raise TimeoutError('no listener marker')
        port = int(proc.stdout.readline().strip())
        listening = now()
        client = http.client.HTTPConnection('127.0.0.1', port, timeout=8)
        client.request('GET', '/sample', headers={'Connection': 'close'})
        response = client.getresponse()
        data = response.read()
        end = now()
        assert response.status == 200 and data == b'harbor\n' and response.getheader('X-Started')
        client.close()
        return [round((t - start)/1e6, 3) for t in (listening, end)]
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
        proc.stdout.close()

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('out', type=Path)
    parser.add_argument('--rounds', type=int, default=25)
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    Path('bin').mkdir(exist_ok=True)
    run(['go', 'build', '-trimpath', '-o', 'bin/go-server', 'src/go/server.go'])
    run(['rustc', '-O', 'src/rust/server.rs', '-o', 'bin/rust-server'])
    commands = {'node':['node','src/node/server.mjs'], 'python':[sys.executable,'src/python/server.py'],
                'go':['bin/go-server'], 'rust':['bin/rust-server']}
    metadata = {'os':platform.system(), 'version':platform.release(), 'machine':platform.machine(),
        'node': run(['node','-v']), 'python':platform.python_version(), 'rust':run(['rustc','--version']),
        'go':run(['go','version']), 'seed':1812, 'rounds':args.rounds,
        'start_utc':datetime.now(timezone.utc).isoformat(timespec='seconds')}
    randomizer = random.Random(metadata['seed'])
    for command in commands.values():
        measure(command)
    with (args.out/'local.csv').open('x',newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['round','order','runtime','listen_ms','first_body_ms'])
        for index in range(1, args.rounds+1):
            order = list(commands)
            randomizer.shuffle(order)
            for rank, name in enumerate(order, 1):
                w.writerow([index,rank,name,*measure(commands[name])])
            f.flush()
    metadata['end_utc'] = datetime.now(timezone.utc).isoformat(timespec='seconds')
    (args.out/'local.json').write_text(json.dumps(metadata,indent=2)+'\n')
    print('Verified', args.rounds * len(commands), 'fresh processes')

if __name__ == '__main__':
    main()
