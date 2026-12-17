"""Collect paired timings on one explicitly named disposable Gregale deployment."""
import argparse
import csv
import http.client
import json
import re
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument('runtime', choices=['node', 'python', 'go', 'rust'])
p.add_argument('slug')
p.add_argument('app_id')
p.add_argument('deployment_id')
p.add_argument('output', type=Path)
p.add_argument('--pairs', type=int, default=8)
p.add_argument('--park-demo', action='store_true', required=True,
               help='Authorize stopping all instances of this disposable demo between pairs')
a = p.parse_args()
if not re.fullmatch('[a-z][a-z0-9-]+', a.slug) or a.output.exists():
    raise SystemExit('Use a valid demo slug and a new output file')

def cli(*args):
    lines = subprocess.check_output(['gregale','--non-interactive','--json','app',*args],
                                    text=True, timeout=60)
    rows = []
    decoder = json.JSONDecoder()
    lines = lines.strip()
    while lines:
        record, pos = decoder.raw_decode(lines)
        rows.append(record)
        lines = lines[pos:].lstrip()
    return rows

def require(condition, msg):
    if not condition:
        raise RuntimeError(msg)

def wait_state(resident):
    for _ in range(30):
        rows = cli('instances',a.slug,'--all')
        current = [x for x in rows if x['deployment_id']==a.deployment_id]
        active = [x for x in rows if x['resident']]
        require(all(x['deployment_id']==a.deployment_id for x in active),
                'Another release is serving. Check the demo before continuing.')
        if resident and len(active)==1 and active[0]['state']=='running':
            return len(active)
        if not resident and not active and any(x['state']=='parked' for x in current):
            return 0
        time.sleep(1)
    raise RuntimeError('Unexpected instance state')

def fetch():
    conn = http.client.HTTPSConnection(a.slug+'.gregale.app', timeout=30)
    try:
        start = time.perf_counter_ns()
        conn.request('GET','/sample',headers={'Connection':'close','Cache-Control':'no-cache'})
        response = conn.getresponse()
        body = response.read()
        ms = (time.perf_counter_ns()-start)/1e6
        stamp = response.getheader('X-Started')
        require(response.status==200 and body==b'harbor\n' and stamp, 'Unexpected response')
        return round(ms,3), stamp
    finally:
        conn.close()

app, = cli('get',a.slug)
require(app['id']==a.app_id and app['min_instances']==0 and app['ram_mb']==512 and
        app['cpu_millicores']==1000 and not app['warm_snapshot_enabled'], 'Unexpected app or sizing')
_, last = fetch()
wait_state(True)
with a.output.open('x',newline='') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow(['runtime','pair','utc','before','after','parked_ms','running_ms','prior_stamp_preserved','pair_stamp_equal'])
    for index in range(1,a.pairs+1):
        require(cli('get',a.slug)[0]['id']==a.app_id, 'App identity changed')
        cli('park',a.slug)
        before = wait_state(False)
        when = datetime.now(timezone.utc).isoformat(timespec='seconds')
        first, marker = fetch()
        after = wait_state(True)
        second, other = fetch()
        w.writerow([a.runtime,index,when,before,after,first,second,last==marker,marker==other])
        last = other
        f.flush()
        print(a.runtime,index,first,second,flush=True)
