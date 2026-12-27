#!/bin/bash
# usage: remote.sh <script-file (posix path)>   runs the file on the home server with bash
W=$(cygpath -w "$1")
powershell -NoProfile -Command "\$p = Start-Process -FilePath 'C:\Windows\System32\OpenSSH\ssh.exe' -ArgumentList '-o','ConnectTimeout=15','-o','BatchMode=yes','USER@SERVER_IP','bash -s' -RedirectStandardInput '$W' -NoNewWindow -Wait -PassThru; exit \$p.ExitCode"
