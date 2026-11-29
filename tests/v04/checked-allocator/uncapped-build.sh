#!/bin/sh
set -eu

if [ "$#" -lt 6 ]; then
    echo 'usage: uncapped-build.sh TIME_FILE CGROUP_FILE STATUS_FILE SECONDS -- COMMAND [ARG ...]' >&2
    exit 2
fi

TIME_FILE=$1
CGROUP_FILE=$2
STATUS_FILE=$3
SECONDS=$4
shift 4
if [ "$1" != "--" ]; then
    echo 'uncapped-build.sh requires -- before COMMAND' >&2
    exit 2
fi
shift
case "$SECONDS" in ''|*[!0-9]*|0) echo 'SECONDS must be positive' >&2; exit 2 ;; esac
if [ "$#" -eq 0 ]; then
    echo 'uncapped-build.sh requires COMMAND' >&2
    exit 2
fi

CAPTURE='
cgroup_file=$2; status_file=$3; seconds=$4; shift 4
rel=$(sed -n "s/^0:://p" /proc/self/cgroup)
[ -n "$rel" ] || exit 125
dir=/sys/fs/cgroup$rel
[ -r "$dir/memory.max" ] && [ -r "$dir/memory.swap.max" ] && [ -r "$dir/memory.peak" ] && [ -r "$dir/memory.events" ] || exit 125
memory_max=$(cat "$dir/memory.max")
swap_max=$(cat "$dir/memory.swap.max")
[ "$memory_max" = max ] && [ "$swap_max" = max ] || { echo "uncapped cgroup required, got memory.max=$memory_max memory.swap.max=$swap_max" >&2; exit 125; }
nice -n 19 timeout --kill-after=30s "$seconds" "$@"
status=$?
peak=$(cat "$dir/memory.peak")
oom_events=0
oom_fields=0
while read -r event count; do
    case "$event" in oom|oom_kill|oom_group_kill)
        oom_events=$((oom_events + count))
        oom_fields=$((oom_fields + 1))
        ;;
    esac
done <"$dir/memory.events"
[ "$oom_fields" -gt 0 ] || exit 125
{
    printf "memory.max=%s\nmemory.swap.max=%s\nmemory.peak=%s\nmemory.accounting=yes\noom_policy=continue\noom_events=%s\ncommand_status=%s\n" "$memory_max" "$swap_max" "$peak" "$oom_events" "$status"
} >"$cgroup_file"
printf "%s\n" "$status" >"$status_file"
[ "$oom_events" = 0 ] || { echo "uncapped build scope recorded $oom_events OOM events" >&2; exit 125; }
exit "$status"
'

exec systemd-run --user --scope --quiet --nice=19 \
    -p MemoryMax=infinity -p MemorySwapMax=infinity \
    -p MemoryAccounting=yes -p OOMPolicy=continue -- \
    /bin/sh -c "$CAPTURE" uncapped-build "$TIME_FILE" "$CGROUP_FILE" "$STATUS_FILE" "$SECONDS" "$@"
