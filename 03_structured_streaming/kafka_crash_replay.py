"""Replay historical CCRS events through an actual local Kafka broker.
Run from the project root with Docker Desktop running. No Kafka Python package needed.
"""
import argparse
import csv
import json
import subprocess
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path


def docker(container, tool, *args, stdin=None, timeout=90):
    command = ['docker', 'exec', '-i', container, '/opt/kafka/bin/' + tool, *args]
    result = subprocess.run(command, input=stdin, text=True, encoding='utf-8',
                            capture_output=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError(f'{tool} failed: {result.stderr.strip() or result.stdout.strip()}')
    return result.stdout


def load_events(path, limit):
    with path.open(encoding='utf-8-sig', errors='replace', newline='') as f:
        reader = csv.DictReader(f)
        columns = {c.strip().casefold(): c for c in reader.fieldnames or []}
        column = next((columns[k] for k in ('collision type description', 'collision_type') if k in columns), None)
        if column is None:
            raise ValueError(f'Collision type column not found. Headers: {reader.fieldnames}')
        events = []
        for row in reader:
            events.append({'event_id': len(events)+1, 'year': 2026,
                           'collision_type': (row.get(column) or '').strip() or 'Unknown'})
            if len(events) == limit:
                break
    if len(events) != limit:
        raise ValueError(f'Only {len(events)} rows available; requested {limit}.')
    return events


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--project', type=Path, default=Path('.'))
    p.add_argument('--container', default='comp644-kafka')
    p.add_argument('--rows', type=int, default=1000)
    p.add_argument('--batch-size', type=int, default=250)
    p.add_argument('--interval', type=float, default=3)
    a = p.parse_args()
    if a.rows < 1 or a.batch_size < 1 or a.interval < 0:
        p.error('Rows and batch size must be positive; interval must be nonnegative.')
    root = a.project.resolve()
    events = load_events(root/'crashes_2026.csv', a.rows)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S%f')
    topic = 'comp644-crashes-' + stamp
    out = root/'03_structured_streaming'/'kafka_results'/stamp
    out.mkdir(parents=True)
    broker = ['--bootstrap-server', 'localhost:9092']
    for attempt in range(30):
        try:
            docker(a.container, 'kafka-topics.sh', *broker, '--list', timeout=12)
            break
        except (RuntimeError, subprocess.TimeoutExpired):
            if attempt == 29:
                raise RuntimeError('Kafka is not ready. Check docker ps and docker logs comp644-kafka.')
            time.sleep(2)
    docker(a.container, 'kafka-topics.sh', *broker, '--create', '--topic', topic,
           '--partitions', '1', '--replication-factor', '1')
    print('Kafka topic created:', topic, flush=True)
    # Start a consumer before sending records; output is actual consumed JSON messages.
    consumer_cmd = ['docker', 'exec', '-i', a.container, '/opt/kafka/bin/kafka-console-consumer.sh',
                    *broker, '--topic', topic, '--from-beginning', '--max-messages', str(a.rows),
                    '--timeout-ms', '120000']
    consumed_path = out/'consumed_events.jsonl'
    batches = []
    t0 = time.monotonic()
    with consumed_path.open('w', encoding='utf-8') as output, (out/'consumer.log').open('w', encoding='utf-8') as errors:
        consumer = subprocess.Popen(consumer_cmd, stdout=output, stderr=errors)
        try:
            for offset in range(0, len(events), a.batch_size):
                batch = [dict(e, replay_batch=offset//a.batch_size+1) for e in events[offset:offset+a.batch_size]]
                payload = ''.join(json.dumps(e, ensure_ascii=True)+'\n' for e in batch)
                docker(a.container, 'kafka-console-producer.sh', *broker, '--topic', topic,
                       '--producer-property', 'acks=all', stdin=payload)
                elapsed = time.monotonic()-t0
                batches.append({'batch': batch[0]['replay_batch'], 'published': len(batch), 'elapsed_seconds': round(elapsed,3)})
                print(f"Published batch {batches[-1]['batch']}: {len(batch)} records", flush=True)
                if offset+len(batch) < len(events):
                    time.sleep(a.interval)
            rc = consumer.wait(timeout=150)
            if rc:
                raise RuntimeError(f'Kafka consumer exited {rc}; inspect {out}/consumer.log')
        finally:
            if consumer.poll() is None:
                consumer.terminate()
                try: consumer.wait(timeout=5)
                except subprocess.TimeoutExpired: consumer.kill(); consumer.wait()
    consumed = [json.loads(line) for line in consumed_path.read_text(encoding='utf-8').splitlines() if line.strip()]
    expected = {e['event_id']: e['collision_type'] for e in events}
    received = {e['event_id']: e['collision_type'] for e in consumed}
    if len(consumed) != len(events) or received != expected:
        raise RuntimeError(f'Validation failed: sent {len(events)}, received {len(consumed)}, unique {len(received)}')
    by_batch = Counter(e['replay_batch'] for e in consumed)
    cumulative = 0
    for b in batches:
        b['consumed'] = by_batch[b['batch']]
        if b['published'] != b['consumed']:
            raise RuntimeError('Batch counts differ.')
        cumulative += b['consumed']
        b['cumulative_consumed'] = cumulative
    with (out/'kafka_batch_metrics.csv').open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(batches[0])); w.writeheader(); w.writerows(batches)
    result = {'source': 'crashes_2026.csv', 'scope': 'first requested historical records; replay, not live traffic feed',
              'topic': topic, 'published': len(events), 'consumed': len(consumed), 'unique_events': len(received),
              'validated': True, 'collision_types': dict(Counter(e['collision_type'] for e in consumed)), 'batches': batches}
    (out/'kafka_results.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(f'KAFKA REPLAY VALIDATED: {len(consumed)} / {len(events)} events', flush=True)
    print('Results:', out)
    try:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        x = [b['batch'] for b in batches]
        for values, title, ylabel, filename, line in [
            ([b['consumed'] for b in batches], 'Kafka replay: events consumed per batch', 'Events', 'kafka_events_per_batch.png', False),
            ([b['cumulative_consumed'] for b in batches], 'Kafka replay: cumulative consumed events', 'Cumulative events', 'kafka_cumulative_events.png', True)]:
            fig, ax = plt.subplots(figsize=(8,4.5))
            if line: ax.plot(x, values, marker='o')
            else: ax.bar(x, values)
            ax.set(title=title, xlabel='Producer replay batch', ylabel=ylabel, xticks=x)
            ax.set_ylim(bottom=0); ax.grid(axis='y', alpha=.2)
            fig.tight_layout(); fig.savefig(out/filename, dpi=180); plt.close(fig)
    except ImportError:
        print('Matplotlib unavailable; JSON and CSV results saved successfully.')

if __name__ == '__main__':
    main()
