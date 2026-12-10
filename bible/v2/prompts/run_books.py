# Waits for the spine, then asks Grok for every book, four at a time. Re-run to fill in whatever is missing.
import os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
here = os.path.dirname(os.path.abspath(__file__)); out = os.path.dirname(here)
spine_path = os.path.join(out, '00_spine.md')
while not (os.path.exists(spine_path) and os.path.getsize(spine_path) > 8000):
    time.sleep(10)
time.sleep(3)
facts = open(os.path.join(here, 'facts.md')).read(); spine = open(spine_path).read()
jobs = []
for i, n in [('knight', 'Dame Solina Varrow'), ('roxy', 'Fenna Rask'), ('witch', 'Delyth Glynn'), ('pirate', 'Captain Nima Corsen'),
             ('princess', 'Princess Marcella Rosemere'), ('valkyrie', 'Revna Harth')]:
    jobs.append(('char_' + i, 't_char.md', i, n, 9000))
for i, n in [('hub', 'The Promise (arrival gate, lantern street and central plaza)'), ('court', 'The Gilded Court'),
             ('hexwood', 'Hexwood Carnival'), ('circuit', 'Velvet Circuit'), ('lagoon', "Siren's Lagoon"), ('revue', 'The Velvet Revue')]:
    jobs.append(('land_' + i, 't_land.md', i, n, 6000))
jobs.append(('parkwide', 't_parkwide.md', '', '', 8000))
def run(job):
    key, tpl, i, n, least = job
    dst = os.path.join(out, key + '.md')
    if os.path.exists(dst) and os.path.getsize(dst) >= least: return key, 'kept'
    p = os.path.join(here, 'p_' + key + '.md')
    open(p, 'w').write(open(os.path.join(here, tpl)).read().replace('{ID}', i).replace('{NAME}', n).replace('{FACTS}', facts).replace('{SPINE}', spine))
    for attempt in range(2):
        with open(dst, 'w') as f, open(os.path.join(here, key + '.err'), 'w') as e:
            subprocess.run(['grok', '--prompt-file', p, '--disable-web-search'], stdout=f, stderr=e, timeout=1500)
        if os.path.getsize(dst) >= least: return key, os.path.getsize(dst)
    return key, 'SHORT %d' % os.path.getsize(dst)
with ThreadPoolExecutor(4) as ex:
    for r in ex.map(run, jobs): print(r, flush=True)
print('BOOKS DONE', flush=True)
