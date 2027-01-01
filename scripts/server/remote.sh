#!/bin/bash
# usage: remote.sh <script-file (posix path)>   runs the file on the home server with bash
W=$(cygpath -w "$1"); : "${HORIZON_SERVER:?Set HORIZON_SERVER to your SSH destination}"
powershell -NoProfile -Command "\$p = Start-Process -FilePath 'C:\Windows\System32\OpenSSH\ssh.exe' -ArgumentList '-o','ConnectTimeout=15','-o','BatchMode=yes','"$HORIZON_SERVER"','bash -s' -RedirectStandardInput '$W' -NoNewWindow -Wait -PassThru; exit \$p.ExitCode"
