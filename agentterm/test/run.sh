#!/bin/bash
# all recordings at the same time, each on its own invisible screen
cd "$(dirname "$0")/.."; D=$HOME/git/dftbplus; S=$HOME/git/slimgl; O=$(mktemp -d); r=0
run(){ timeout 50 xvfb-run -a -s "-screen 0 1400x1000x24" python3 test/check.py "$@" > $O/$1 2>&1; }
run claude $S bvh.rs=$S/src/bvh.rs truss.png=$S/debug/examples/truss.png & P="$P $!"
run codex $D AtomicSystem.py=$D/pyBall/AtomicSystem.py Icon.png=$D/doc/images/DFTB-Plus-Icon.png & P="$P $!"
run agy $D AtomicSystem.py=$D/pyBall/AtomicSystem.py Icon.png=$D/doc/images/DFTB-Plus-Icon.png & P="$P $!"
timeout 50 xvfb-run -a python3 test/keys.py > $O/keys 2>&1 & P="$P $!"
timeout 50 xvfb-run -a python3 test/shell.py > $O/shell 2>&1 & P="$P $!"
timeout 50 python3 test/logs.py > $O/logs 2>&1 & P="$P $!"
timeout 55 xvfb-run -a -s "-screen 0 1100x800x24" python3 test/tabs.py > $O/tabs 2>&1 & P="$P $!"
timeout 55 xvfb-run -a -s "-screen 0 1100x800x24" python3 test/menus.py > $O/menus 2>&1 & P="$P $!"
for p in $P; do wait $p || r=1; done; grep -h -v -E "GArray|^$" $O/*; exit $r
