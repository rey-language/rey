#!/bin/sh
# Shared cache for native Rey test drivers built from compiler sources.

if [ -n "${ROOT:-}" ] && [ -d "$ROOT/rey-compiler" ]; then
    _REY_DRIVER_REPO_ROOT=$(CDPATH= cd -- "$ROOT" && pwd -P)
else
    _REY_DRIVER_REPO_ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/../../.." && pwd -P)
fi

rey_build_cached_driver() {
    if [ "$#" -lt 3 ]; then
        echo 'usage: rey_build_cached_driver ENGINE SOURCE OUTPUT [BUILD-OPTIONS...]' >&2
        return 2
    fi

    _rey_engine=$1
    _rey_source=$2
    _rey_output=$3
    shift 3

    case "$_rey_engine" in /*) ;; *) _rey_engine="$(pwd -P)/$_rey_engine" ;; esac
    case "$_rey_source" in /*) ;; *) _rey_source="$(pwd -P)/$_rey_source" ;; esac
    case "$_rey_output" in /*) ;; *) _rey_output="$(pwd -P)/$_rey_output" ;; esac

    if [ -n "${REY_TEST_DRIVER:-}" ] && [ -x "$REY_TEST_DRIVER" ]; then
        _rey_prebuilt=$REY_TEST_DRIVER
        case "$_rey_prebuilt" in /*) ;; *) _rey_prebuilt="$(pwd -P)/$_rey_prebuilt" ;; esac
        if [ "$_rey_prebuilt" != "$_rey_output" ]; then
            mkdir -p "$(dirname -- "$_rey_output")"
            cp "$_rey_prebuilt" "$_rey_output"
            chmod +x "$_rey_output"
        fi
        if [ -n "${REY_DRIVER_BUILD_TIME:-}" ]; then
            printf 'prebuilt driver reused: %s\n' "$_rey_prebuilt" >"$REY_DRIVER_BUILD_TIME"
        fi
        return 0
    fi

    _rey_source_root=$(CDPATH= cd -- "$(dirname -- "$_rey_source")" && pwd -P)
    _rey_cache=${REY_DRIVER_CACHE:-"$_REY_DRIVER_REPO_ROOT/build/v04/driver-cache"}
    case "$_rey_cache" in /*) ;; *) _rey_cache="$(pwd -P)/$_rey_cache" ;; esac

    _rey_key=$(
        {
            sha256sum "$_rey_engine"
            (
                cd "$_rey_source_root"
                find . -type f -print0 | LC_ALL=C sort -z | xargs -0 -r sha256sum
            )
            printf '%s\n' "$@"
            _rey_hash_runtime=0
            for _rey_arg do
                if [ "$_rey_hash_runtime" -eq 1 ] && [ -d "$_rey_arg" ]; then
                    (
                        cd "$_rey_arg"
                        find . -type f -print0 | LC_ALL=C sort -z | xargs -0 -r sha256sum
                    )
                fi
                case "$_rey_arg" in
                    --runtime-dir|--runtime-root) _rey_hash_runtime=1 ;;
                    *) _rey_hash_runtime=0 ;;
                esac
            done
        } | sha256sum | awk '{print $1}'
    )
    _rey_cached="$_rey_cache/$_rey_key/driver"
    mkdir -p "$_rey_cache"

    if [ ! -x "$_rey_cached" ]; then
        _rey_lock="$_rey_cache/$_rey_key.lock"
        while ! mkdir "$_rey_lock" 2>/dev/null; do
            if [ -x "$_rey_cached" ]; then break; fi
            if [ -f "$_rey_lock/pid" ]; then
                _rey_lock_pid=$(cat "$_rey_lock/pid" 2>/dev/null || true)
                case "$_rey_lock_pid" in
                    ''|*[!0-9]*) ;;
                    *) if ! ps -p "$_rey_lock_pid" >/dev/null 2>&1; then rm -rf "$_rey_lock"; fi ;;
                esac
            fi
            sleep 1
        done
        if [ ! -x "$_rey_cached" ]; then
            printf '%s\n' "$$" >"$_rey_lock/pid"
            _rey_tmp="$_rey_cache/$_rey_key.tmp.$$"
            rm -rf "$_rey_tmp"
            mkdir -p "$_rey_tmp"
            if [ -n "${REY_DRIVER_BUILD_CALLBACK:-}" ]; then
                if ! "$REY_DRIVER_BUILD_CALLBACK" "$_rey_engine" "$_rey_source" "$_rey_tmp/driver" "$@"; then
                    rm -rf "$_rey_tmp" "$_rey_lock"
                    return 1
                fi
            elif [ -n "${REY_DRIVER_BUILD_TIMEOUT:-}" ]; then
                if [ -n "${REY_DRIVER_BUILD_TIME:-}" ]; then
                    if ! /usr/bin/time -v -o "$REY_DRIVER_BUILD_TIME" timeout "$REY_DRIVER_BUILD_TIMEOUT" "$_rey_engine" build "$_rey_source" -o "$_rey_tmp/driver" "$@"; then
                        rm -rf "$_rey_tmp" "$_rey_lock"
                        return 1
                    fi
                elif ! timeout "$REY_DRIVER_BUILD_TIMEOUT" "$_rey_engine" build "$_rey_source" -o "$_rey_tmp/driver" "$@"; then
                    rm -rf "$_rey_tmp" "$_rey_lock"
                    return 1
                fi
            else
                if [ -n "${REY_DRIVER_BUILD_TIME:-}" ]; then
                    if ! /usr/bin/time -v -o "$REY_DRIVER_BUILD_TIME" "$_rey_engine" build "$_rey_source" -o "$_rey_tmp/driver" "$@"; then
                        rm -rf "$_rey_tmp" "$_rey_lock"
                        return 1
                    fi
                elif ! "$_rey_engine" build "$_rey_source" -o "$_rey_tmp/driver" "$@"; then
                    rm -rf "$_rey_tmp" "$_rey_lock"
                    return 1
                fi
            fi
            chmod +x "$_rey_tmp/driver"
            mkdir -p "$_rey_cache/$_rey_key"
            mv "$_rey_tmp/driver" "$_rey_cached"
            rm -rf "$_rey_tmp" "$_rey_lock"
        else
            rm -rf "$_rey_lock"
        fi
    fi

    if [ -n "${REY_DRIVER_BUILD_TIME:-}" ] && [ ! -f "$REY_DRIVER_BUILD_TIME" ]; then
        printf 'cached driver reused: %s\n' "$_rey_cached" >"$REY_DRIVER_BUILD_TIME"
    fi

    mkdir -p "$(dirname -- "$_rey_output")"
    cp "$_rey_cached" "$_rey_output"
    chmod +x "$_rey_output"
}

# Resolve the one shared native compiler used by the v0.4 gates. All suites
# consume this same compiler; the source hash makes direct invocations safe
# when a caller has not prebuilt it yet.
rey_resolve_driver() {
    if [ "$#" -ne 3 ]; then
        echo 'usage: rey_resolve_driver SOURCE_ROOT SEED OUTPUT_DIRECTORY' >&2
        return 2
    fi

    _rey_root=$(CDPATH= cd -- "$1" && pwd -P)
    _rey_seed=$2
    case "$_rey_seed" in /*) ;; *) _rey_seed="$(pwd -P)/$_rey_seed" ;; esac
    _rey_out=$3
    case "$_rey_out" in /*) ;; *) _rey_out="$(pwd -P)/$_rey_out" ;; esac

    if [ -n "${REY_DRIVER:-}" ] && [ -x "$REY_DRIVER" ]; then
        case "$REY_DRIVER" in /*) printf '%s\n' "$REY_DRIVER" ;; *) printf '%s/%s\n' "$(pwd -P)" "$REY_DRIVER" ;; esac
        return 0
    fi
    test -x "$_rey_seed" || { echo "seed compiler is not executable: $_rey_seed" >&2; return 1; }

    _rey_cache=${REY_DRIVER_CACHE:-"$_rey_root/../build/driver-cache"}
    case "$_rey_cache" in /*) ;; *) _rey_cache="$(pwd -P)/$_rey_cache" ;; esac
    _rey_key=$(
        {
            sha256sum "$_rey_seed"
            for _rey_tree in "$_rey_root/rey-compiler" "$_rey_root/runtime-rey" "$_rey_root/std/src"; do
                if [ -d "$_rey_tree" ]; then
                    (
                        cd "$_rey_tree"
                        find . -type f -print0 | LC_ALL=C sort -z | xargs -0 -r sha256sum
                    )
                fi
            done
            printf '%s\n' 'target=linux-x64' 'managed=1' 'regions=1'
            printf 'stdlib_path=%s\n' "${REY_STD_PATH:-}"
        } | sha256sum | awk '{print $1}'
    )
    _rey_cached="$_rey_cache/$_rey_key/rey"
    mkdir -p "$_rey_cache"
    if [ ! -x "$_rey_cached" ]; then
        _rey_lock="$_rey_cache/$_rey_key.lock"
        while ! mkdir "$_rey_lock" 2>/dev/null; do
            if [ -x "$_rey_cached" ]; then break; fi
            if [ -f "$_rey_lock/pid" ]; then
                _rey_lock_pid=$(cat "$_rey_lock/pid" 2>/dev/null || true)
                case "$_rey_lock_pid" in
                    ''|*[!0-9]*) ;;
                    *) if ! ps -p "$_rey_lock_pid" >/dev/null 2>&1; then rm -rf "$_rey_lock"; fi ;;
                esac
            fi
            sleep 1
        done
        if [ ! -x "$_rey_cached" ]; then
            printf '%s\n' "$$" >"$_rey_lock/pid"
            _rey_tmp="$_rey_cache/$_rey_key.tmp.$$"
            rm -rf "$_rey_tmp"
            mkdir -p "$_rey_tmp"
            if [ -n "${REY_DRIVER_BUILD_TIME:-}" ]; then
                if ! /usr/bin/time -v -o "$REY_DRIVER_BUILD_TIME" "$_rey_seed" build "$_rey_root/rey-compiler/native-main.rey" \
                    -o "$_rey_tmp/rey" --target linux-x64 --regions --managed \
                    >"${REY_DRIVER_BUILD_STDOUT:-/dev/null}" 2>"${REY_DRIVER_BUILD_STDERR:-/dev/null}"; then
                    rm -rf "$_rey_tmp" "$_rey_lock"
                    return 1
                fi
            elif ! "$_rey_seed" build "$_rey_root/rey-compiler/native-main.rey" \
                -o "$_rey_tmp/rey" --target linux-x64 --regions --managed; then
                rm -rf "$_rey_tmp" "$_rey_lock"
                return 1
            fi
            chmod +x "$_rey_tmp/rey"
            mkdir -p "$_rey_cache/$_rey_key"
            mv "$_rey_tmp/rey" "$_rey_cached"
            rm -rf "$_rey_tmp" "$_rey_lock"
        else
            rm -rf "$_rey_lock"
        fi
    fi

    if [ -n "${REY_DRIVER_BUILD_TIME:-}" ] && [ ! -f "$REY_DRIVER_BUILD_TIME" ]; then
        printf 'cached native compiler reused: %s\n' "$_rey_cached" >"$REY_DRIVER_BUILD_TIME"
    fi
    mkdir -p "$_rey_out"
    printf '%s\n' "$_rey_cached"
}
