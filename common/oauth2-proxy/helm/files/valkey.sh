#!/bin/sh
# Starts Valkey ("server") or Valkey Sentinel ("sentinel") in one pod of the
# oauth2-proxy-valkey StatefulSet. Valkey keeps no data on disk, so a restarted
# server is empty and must never become the primary while another server still
# holds the sessions; see README.md.
set -eu

mode="$1"
master_name=kubeflow-sessions
domain="${SERVICE_NAME}.${POD_NAMESPACE}.svc"
self="$(hostname).${domain}"
configuration="/data/${mode}.conf"

valkey_command_line() {
    valkey-cli -t 2 --no-auth-warning -a "$VALKEY_PASSWORD" "$@"
}

# Prints the primary that the Sentinel of another pod names, or nothing if no
# other Sentinel answers. Only addresses of this StatefulSet are accepted, so an
# error message is never taken for an address.
primary_named_by_other_sentinels() {
    ordinal=0
    while [ "$ordinal" -lt "$REPLICAS" ]; do
        peer="${SERVICE_NAME}-${ordinal}.${domain}"
        ordinal=$((ordinal + 1))
        [ "$peer" = "$self" ] && continue
        address=$(valkey_command_line -h "$peer" -p 26379 \
            sentinel get-master-addr-by-name "$master_name" 2>/dev/null | head -n 1) || true
        case "$address" in
        "${SERVICE_NAME}"-*".${domain}")
            echo "$address"
            return
            ;;
        esac
    done
}

start_server() {
    # The Sentinels of the other pods still name this pod as the primary until
    # they have failed over, about ten seconds after it stopped. Starting as the
    # primary before that would make the replicas copy an empty data set.
    attempts=0
    primary=$(primary_named_by_other_sentinels)
    while [ "$primary" = "$self" ] && [ "$attempts" -lt 45 ]; do
        echo "The other Sentinels still name this pod as the primary; waiting for the failover"
        sleep 2
        attempts=$((attempts + 1))
        primary=$(primary_named_by_other_sentinels)
    done
    # No other Sentinel answers on a new installation or after every pod was
    # restarted: the first pod is then the primary.
    if [ -z "$primary" ]; then
        primary="${SERVICE_NAME}-0.${domain}"
    fi

    cat >"$configuration" <<EOF
port 6379
dir /data
requirepass "${VALKEY_PASSWORD}"
masterauth "${VALKEY_PASSWORD}"
replica-announce-ip ${self}
save ""
appendonly no
maxmemory ${VALKEY_MAXIMUM_MEMORY}
maxmemory-policy volatile-lru
EOF
    if [ "$primary" = "$self" ]; then
        echo "Starting as the primary"
    else
        echo "Starting as a replica of ${primary}"
        echo "replicaof ${primary} 6379" >>"$configuration"
    fi
    exec valkey-server "$configuration"
}

start_sentinel() {
    # The Sentinel monitors the primary that the server in this pod replicates,
    # or this pod if the server is the primary.
    until role=$(valkey_command_line -h 127.0.0.1 -p 6379 role 2>/dev/null) &&
        { [ "$(echo "$role" | head -n 1)" = master ] || [ "$(echo "$role" | head -n 1)" = slave ]; }; do
        sleep 1
    done
    if [ "$(echo "$role" | head -n 1)" = master ]; then
        primary="$self"
    else
        primary=$(echo "$role" | sed -n 2p)
    fi

    cat >"$configuration" <<EOF
port 26379
dir /data
requirepass "${VALKEY_PASSWORD}"
sentinel sentinel-pass "${VALKEY_PASSWORD}"
sentinel resolve-hostnames yes
sentinel announce-hostnames yes
sentinel announce-ip ${self}
sentinel monitor ${master_name} ${primary} 6379 2
sentinel auth-pass ${master_name} "${VALKEY_PASSWORD}"
sentinel down-after-milliseconds ${master_name} 5000
sentinel failover-timeout ${master_name} 20000
sentinel parallel-syncs ${master_name} 1
EOF
    echo "Monitoring the primary ${primary}"
    exec valkey-sentinel "$configuration"
}

case "$mode" in
server) start_server ;;
sentinel) start_sentinel ;;
*)
    echo "Usage: $0 server|sentinel" >&2
    exit 2
    ;;
esac
