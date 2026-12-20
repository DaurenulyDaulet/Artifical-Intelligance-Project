set -eu
export PATH="$(pg_config --bindir):$PATH"
initdb -D /tmp/db -A trust --no-locale -E UTF8 >/dev/null
pg_ctl -D /tmp/db -l /tmp/pg.log -o "-k /tmp -c listen_addresses='' -c shared_buffers=16MB" -w start >/dev/null
python -c 'import json,sys,pathlib
for name,src in json.load(sys.stdin).items():
 assert name in ("app.py","test_suite.py")
 pathlib.Path(name).write_text(src)'
python -m pytest -q --tb=short -p no:cacheprovider test_suite.py
