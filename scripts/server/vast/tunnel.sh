#!/bin/bash
# all names of the helpers' model server lead to the fast machine
while true; do $(cat ~/horizon/work/vast/ssh2.cmd) -N -o ExitOnForwardFailure=yes -L 28081:127.0.0.1:8000 -L 28082:127.0.0.1:8000 -L 28084:127.0.0.1:8000; sleep 4; ~/horizon/bin/vast show | grep "^68047329" | grep -q running || break; done
