#!/bin/bash
# detach.sh LOG CMD...  Run CMD in a new session (setsid: it survives the shell, terminal or agent session that started it),
# kept awake by caffeinate -i (no idle sleep; closing the lid on battery still sleeps), output appended to LOG. Prints the PID
# (of caffeinate; CMD is its child, and caffeinate exits when CMD does).
log=$1; shift
nohup perl -MPOSIX -e 'POSIX::setsid() or die "setsid: $!"; exec @ARGV' -- caffeinate -i "$@" >> "$log" 2>&1 < /dev/null &
echo $!
