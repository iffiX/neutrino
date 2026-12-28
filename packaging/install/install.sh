#!/bin/sh
# Install one Neutrino package on macOS or Linux: the hub, the agent or the
# client. With --uninstall, remove the Neutrino packages this machine holds.
#
#   curl -fsSL https://github.com/iffiX/neutrino/releases/latest/download/install.sh | sh
#   curl -fsSL https://github.com/iffiX/neutrino/releases/latest/download/install.sh | sh -s -- agent
#   curl -fsSL https://github.com/iffiX/neutrino/releases/latest/download/install.sh | sh -s -- --uninstall
#   curl -fsSL https://cnb.cool/iffi-X/neutrino/-/git/raw/main/packaging/install/install.sh | sh
#
# EDITION is the edition whose hub or agent this script installs, and
# RELEASE_SITES that edition's release sites its build stamped. The client
# names no edition and comes from CLIENT_RELEASE_SITES, every site of both
# editions. A checkout names no site.
# The output is numbered steps. The latest release's tag is read from
# latest.json on the sites and, for the site on GITHUB_HOST, from GitHub's
# API. Every site is tested for TEST_S seconds in all, and the package comes
# from the fastest, over CONNECTIONS connections when its fastest test
# connection measured under PARALLEL_BELOW bytes a second; a site that fails or serves other
# bytes hands the download to the next one. For the site on GITHUB_HOST the
# script first reads GitHub's addresses from HOSTS_URL, and DNS is used when
# that file is not reached. NEUTRINO_VERSION names the release, such as
# v0.5.0; the latest when unset. NEUTRINO_ASSET_DIR names a directory
# holding SHA256SUMS and the packages, which are installed from there with
# nothing downloaded.
#
# --uninstall lists the Neutrino packages it finds, asks once, and removes
# them in the order client, agent, hub, each keeping its configuration; a
# component named limits it to that one, and --yes asks nothing.
#
# Run as a person, the script asks for the sudo password once, before it
# downloads or removes anything, and keeps sudo's ticket fresh until it
# ends: the install, the hub's setup and the hub's own agent ask nothing
# more. An account sudo already lets in without a password is asked
# nothing. On the RHEL family EPEL is enabled under the same sudo before
# the install. While another program holds the package manager's lock, each
# install waits up to LOCK_WAIT_S seconds and names it. While cloud-init
# sets the machine up, the script first waits up to LOCK_WAIT_S seconds for
# it, unless cloud-init runs the script. An apt install that finds no
# version of a dependency runs apt-get update once and tries again.
set -eu

# The edition this script installs; the mainland source tree stamps it cn.
EDITION="intl"
# The release sites, each as the address of a tag's files, {tag} in it, then
# the address of latest.json, every address parted by a space: the
# edition's, and the client's.
RELEASE_SITES=""
CLIENT_RELEASE_SITES=""
# The host of the GitHub release site, GitHub's API of repositories, the
# names GitHub's file servers answer to, and the site the hosts file is
# read from, with the one file-server name it lists.
GITHUB_HOST=github.com
GITHUB_API=https://api.github.com/repos
GITHUB_FILE_HOSTS="release-assets.githubusercontent.com objects.githubusercontent.com"
HOSTS_URL=https://raw.hellogithub.com/hosts
HOSTS_FILE_NAME=objects.githubusercontent.com
# Addresses of GitHub's file servers that served a release file on
# 2026-12-27, tried after DNS and the hosts file's.
GITHUB_FILE_ADDRESSES="185.199.108.133 185.199.109.133 185.199.110.133 185.199.111.133 185.199.108.154 185.199.109.154 185.199.110.154 185.199.111.154 151.101.0.133 151.101.64.133 151.101.128.133 151.101.192.133"  # scan: allow
# The short name of the mainland release site's host.
CNB_HOST=cnb.cool
# How long, in seconds: the hosts file is waited for, latest.json and the
# API's listing are, the test of the sites takes in all, one ask for a
# signed address may take, GitHub is asked again when its turn comes with
# no signed address, a connection may take to open, and a download may
# receive nothing before its site counts as stalled.
HOSTS_WAIT_S=1.5
LATEST_WAIT_S=5
TEST_S=3
LINK_TRY_S=4
LINK_WAIT_S=60
CONNECT_S=4
STALL_S=20
# The bytes one test connection asks for, and the speed in bytes a second
# of a site's fastest test connection under which the download uses
# CONNECTIONS connections.
SAMPLE_BYTES=4194304
PARALLEL_BELOW=2000000
CONNECTIONS=16
# A range is one part in RANGES_PER_CONNECTION of one connection's share of
# the file, within RANGE_MIN_BYTES and RANGE_MAX_BYTES. Every LOOK_S seconds
# a connection that received less than SLOW_PERCENT of the average
# connection's speed is closed, and one under SLOW_FLOOR_BYTES a second for
# LOOK_S seconds ends; its range goes on from where it stopped. A range
# that receives nothing RANGE_TRIES times in a row stops the site.
RANGES_PER_CONNECTION=8
RANGE_MIN_BYTES=262144
RANGE_MAX_BYTES=1048576
LOOK_S=8
SLOW_PERCENT=50
SLOW_FLOOR_BYTES=1024
RANGE_TRIES=30
SMALL_TRIES=8
BAR_WIDTH=24
# The column the dots of a step's result line reach.
RESULT_COLUMN=44
OS_RELEASE=/etc/os-release
# The EPEL release package for RHEL, the major release and .noarch.rpm after
# it, as EPEL's own instructions name it.
EPEL_RELEASE_PREFIX=https://dl.fedoraproject.org/pub/epel/epel-release-latest-
# The agent's binding to its hub on each system: a machine that holds one
# has joined, and is not told to join again.
AGENT_BINDING_LINUX=/etc/neutrino/agent/agent.json
AGENT_BINDING_MACOS="/Library/Application Support/Neutrino/agent/config/agent.json"
# A person's client bindings under their home on each system: a person who
# holds one has joined, and is not told to join again.
CLIENT_BINDINGS_LINUX=.config/neutrino/client/client.json
CLIENT_BINDINGS_MACOS="Library/Application Support/Neutrino/client/client.json"
# The hub's command where its package puts it on each system, which a root
# shell's PATH may not name.
HUB_COMMAND_LINUX=/usr/bin/nhub
HUB_COMMAND_MACOS=/usr/local/bin/nhub
# The hub's panel settings on each system: a hub whose settings hold a
# password hash, not the example's placeholder, has been set up.
HUB_SETTINGS_LINUX=/etc/neutrino/hub/web/settings.json
HUB_SETTINGS_MACOS="/Library/Application Support/Neutrino/hub/config/web/settings.json"
# The order --uninstall removes the packages in, and what each package puts
# on macOS: the hub's app, tree, LaunchDaemon, job and command, the agent's
# program tree and command, the client's app, jobs and command.
UNINSTALL_ORDER="client agent hub"
MACOS_HUB_APP="/Applications/Neutrino Hub.app"
MACOS_HUB_TREE="/Library/Application Support/Neutrino/hub/app"
MACOS_HUB_UNIT=/Library/LaunchDaemons/com.neutrino.hub.plist
MACOS_HUB_JOB=system/com.neutrino.hub
MACOS_AGENT_TREE="/Library/Application Support/Neutrino/agent"
MACOS_AGENT_COMMAND=/usr/local/bin/nagent
MACOS_CLIENT_APP="/Applications/Neutrino Client.app"
MACOS_CLIENT_JOB=system/com.neutrino.client.daemon
MACOS_CLIENT_UNITS="/Library/LaunchDaemons/com.neutrino.client.*.plist"
MACOS_CLIENT_COMMAND=/usr/local/bin/nclient
# The receipt name of each component's macOS package, the component after
# it.
MACOS_RECEIPT_PREFIX=com.neutrino.
# How long an install waits for another program to finish with the package
# manager, in seconds, as the agent's own installs wait.
LOCK_WAIT_S=300
# The locks apt holds, dpkg's front end's and the package lists' that
# apt-get update writes, the files dnf 4 names the holder of each of its own
# locks in, what dnf 5 prints when another transaction holds the rpm lock,
# the file pacman makes while it runs, and the names of the processes that
# make it.
APT_LOCKS="/var/lib/dpkg/lock-frontend /var/lib/apt/lists/lock"
DNF_LOCK_FILES="/var/lib/dnf/rpmdb_lock.pid /var/cache/dnf/metadata_lock.pid /var/cache/dnf/download_lock.pid"
DNF_LOCK_TEXT="rpm transaction lock"
PACMAN_LOCK=/var/lib/pacman/db.lck
PACMAN_LOCK_HOLDERS="pacman packagekitd pamac-daemon"
# What apt prints in C when its package lists name no version of a
# dependency, or a version the archive no longer serves.
APT_STALE_LISTS_TEXT="unmet dependencies|not installable|has no installation candidate|Unable to locate package|Unable to fetch some archives"
# What pacman prints in C when its package lists name no version of a
# dependency, or a version the mirror no longer serves.
PACMAN_STALE_LISTS_TEXT="could not satisfy dependencies|unable to satisfy dependency|failed retrieving file|failed to retrieve some files"
# Where the kernel lists the file locks held, and shows each process.
PROC_LOCKS=/proc/locks
PROC_DIR=/proc

fail() {
    echo "$1" >&2
    exit 1
}

# The machine as the package names spell it.
machine_name() {
    case "$1" in
        arm64 | aarch64) echo arm64 ;;
        x86_64 | amd64) echo amd64 ;;
        *) return 1 ;;
    esac
}

# The Linux package family a distribution installs: deb, rpm or arch.
linux_family() {
    [ -r "$1" ] || return 1
    ids=$(
        # shellcheck disable=SC1090
        . "$1"
        echo "${ID:-} ${ID_LIKE:-}"
    )
    for id in $ids; do
        case "$id" in
            debian | ubuntu | raspbian) echo deb && return 0 ;;
            fedora | rhel | centos | rocky | almalinux) echo rpm && return 0 ;;
            arch | archlinux | manjaro | endeavouros) echo arch && return 0 ;;
        esac
    done
    return 1
}

# The whole name of a process: the last part of the first word of its
# command line that begins with the kernel's name of it, which the kernel
# cuts at 15 characters; that name where no word does.
process_name() {
    comm=$(cat "$PROC_DIR/$1/comm" 2>/dev/null) || return 0
    name=$(tr '\0' '\n' <"$PROC_DIR/$1/cmdline" 2>/dev/null | while IFS= read -r word; do
        case "${word##*/}" in
            ("$comm"*) echo "${word##*/}" && break ;;
        esac
    done)
    echo "${name:-$comm}"
}

# The process that holds the package manager's lock of a package family:
# one of apt's locks as the kernel lists it, one of dnf 4's locks by its
# file, or a process of pacman's holders while its lock file stands. Empty
# when none does.
lock_holder() {
    case "$1" in
        deb)
            for file in $APT_LOCKS; do
                inode=$(stat -c %i "$file" 2>/dev/null) || continue
                pid=$(awk -v inode=":$inode" '$2 != "->" && $5 > 0 \
                    && substr($6, length($6) - length(inode) + 1) == inode { print $5; exit }' \
                    "$PROC_LOCKS" 2>/dev/null) || pid=""
                if [ -n "$pid" ]; then
                    echo "$pid"
                    return 0
                fi
            done
            ;;
        rpm)
            for file in $DNF_LOCK_FILES; do
                pid=$(cat "$file" 2>/dev/null) || continue
                case "$pid" in
                    "" | *[!0-9]*) continue ;;
                esac
                if [ -d "$PROC_DIR/$pid" ]; then
                    echo "$pid"
                    return 0
                fi
            done
            ;;
        arch)
            [ -e "$PACMAN_LOCK" ] || return 0
            for directory in "$PROC_DIR"/[0-9]*; do
                comm=$(cat "$directory/comm" 2>/dev/null) || continue
                case " $PACMAN_LOCK_HOLDERS " in
                    *" $comm "*)
                        echo "${directory##*/}"
                        return 0
                        ;;
                esac
            done
            ;;
    esac
}

# Wait while another program holds the package manager's lock, naming each
# holder once, and stop with one sentence after LOCK_WAIT_S seconds.
wait_for_package_manager() {
    waited=0
    named=""
    pid=$(lock_holder "$1")
    while [ -n "$pid" ]; do
        holder="$(process_name "$pid") (process $pid)"
        if [ "$waited" -ge "$LOCK_WAIT_S" ]; then
            fail "$holder still holds the package manager after $LOCK_WAIT_S seconds; nothing was installed. Run this script again once it has finished."
        fi
        if [ "$holder" != "$named" ]; then
            echo "Waiting up to $LOCK_WAIT_S seconds for $holder to finish with the package manager"
            named=$holder
        fi
        sleep 1
        waited=$((waited + 1))
        pid=$(lock_holder "$1")
    done
}

# Whether cloud-init runs this script: a process the script descends from
# has the name cloud-init.
is_run_by_cloud_init() {
    pid=$$
    while [ -n "$pid" ] && [ "$pid" -gt 1 ]; do
        [ "$(process_name "$pid")" != cloud-init ] || return 0
        pid=$(sed -n 's/^PPid:[[:space:]]*//p' "$PROC_DIR/$pid/status" 2>/dev/null) || return 1
    done
    return 1
}

# Wait while cloud-init sets the machine up, with one line, and stop with
# one sentence after LOCK_WAIT_S seconds. cloud-init runs the package
# manager several times, apt-get update first, with gaps between the runs.
wait_for_cloud_init() {
    command -v cloud-init >/dev/null 2>&1 || return 0
    case "$(cloud-init status 2>/dev/null)" in
        *"status: running"*) ;;
        *) return 0 ;;
    esac
    ! is_run_by_cloud_init || return 0
    echo "Waiting up to $LOCK_WAIT_S seconds for cloud-init to finish setting up this machine"
    code=0
    timeout "$LOCK_WAIT_S" cloud-init status --wait >/dev/null 2>&1 || code=$?
    [ "$code" != 124 ] \
        || fail "cloud-init is still setting up this machine after $LOCK_WAIT_S seconds; nothing was installed. Run this script again once it has finished."
}

# Install a deb with apt once no other program holds its locks. An install
# whose output names stale package lists runs apt-get update once, then the
# install again.
install_deb() {
    for attempt in first last; do
        wait_for_package_manager deb
        {
            code=0
            $as_root env LC_ALL=C apt-get install -y -o DPkg::Lock::Timeout="$LOCK_WAIT_S" "$1" 2>&1 \
                || code=$?
            echo "$code" >"$work/apt_exit"
        } | tee "$work/apt_out"
        code=$(cat "$work/apt_exit")
        [ "$code" != 0 ] || return 0
        if [ "$attempt" = last ] || ! grep -Eq "$APT_STALE_LISTS_TEXT" "$work/apt_out"; then
            return "$code"
        fi
        echo "Updating the package lists to find the package's dependencies"
        wait_for_package_manager deb
        $as_root apt-get update -o DPkg::Lock::Timeout="$LOCK_WAIT_S" || return
    done
}

# Wait while a process holds pacman's lock file. A file no process holds is
# what a cut run left, and is removed.
wait_for_pacman() {
    wait_for_package_manager arch
    $as_root rm -f "$PACMAN_LOCK"
}

# Install an Arch package with pacman once no process holds its lock file. An
# install whose output names stale package lists runs pacman -Sy once, then
# the install again.
install_arch() {
    for attempt in first last; do
        wait_for_pacman
        {
            code=0
            $as_root env LC_ALL=C pacman -U --noconfirm "$1" 2>&1 || code=$?
            echo "$code" >"$work/pacman_exit"
        } | tee "$work/pacman_out"
        code=$(cat "$work/pacman_exit")
        [ "$code" != 0 ] || return 0
        if [ "$attempt" = last ] || ! grep -Eq "$PACMAN_STALE_LISTS_TEXT" "$work/pacman_out"; then
            return "$code"
        fi
        echo "Updating the package lists to find the package's dependencies"
        wait_for_pacman
        $as_root pacman -Sy --noconfirm || return
    done
}

# Run dnf under root once no other program holds its lock: dnf 4's by the
# wait above, and dnf 5's by running again each second while its output
# names the rpm transaction lock, up to LOCK_WAIT_S seconds.
run_dnf() {
    tried=0
    while :; do
        wait_for_package_manager rpm
        {
            code=0
            $as_root dnf "$@" 2>&1 || code=$?
            echo "$code" >"$work/dnf_exit"
        } | tee "$work/dnf_out"
        code=$(cat "$work/dnf_exit")
        [ "$code" != 0 ] || return 0
        grep -q "$DNF_LOCK_TEXT" "$work/dnf_out" || return "$code"
        if [ "$tried" -ge "$LOCK_WAIT_S" ]; then
            fail "Another transaction still holds the package manager after $LOCK_WAIT_S seconds; nothing was installed. Run this script again once it has finished."
        fi
        [ "$tried" -gt 0 ] \
            || echo "Waiting up to $LOCK_WAIT_S seconds for another transaction to finish with the package manager"
        sleep 1
        tried=$((tried + 1))
    done
}

# Enable EPEL on the RHEL family, which every package's dependencies need
# there: the hub's fail2ban and arp-scan, the agent's and the client's
# xdotool. The steps are EPEL's own, CRB first: Rocky, AlmaLinux and CentOS
# take epel-release, RHEL CodeReady Builder and the EPEL release package. Any
# other system takes no step.
enable_epel() {
    [ -r "$1" ] || return 0
    release=$(
        # shellcheck disable=SC1090
        . "$1"
        echo "${ID:-} ${VERSION_ID:-}"
    )
    id=${release%% *}
    major=${release#* }
    major=${major%%.*}
    case "$id" in
        rocky | almalinux | centos)
            echo "Enabling CRB and EPEL, which the package's dependencies come from"
            if ! { run_dnf config-manager --set-enabled crb \
                && run_dnf install -y epel-release; }; then
                fail "EPEL could not be enabled; nothing was installed."
            fi
            ;;
        rhel)
            echo "Enabling CodeReady Builder and EPEL, which the package's dependencies come from"
            if ! { $as_root subscription-manager repos --enable "codeready-builder-for-rhel-$major-$(uname -m)-rpms" \
                && run_dnf install -y "$EPEL_RELEASE_PREFIX$major.noarch.rpm"; }; then
                fail "EPEL could not be enabled; nothing was installed."
            fi
            ;;
    esac
}

# What this script's edition's file names hold before the extension; a
# client's hold nothing.
edition_suffix() {
    if [ "$EDITION" = cn ] && [ "$1" != client ]; then
        echo "-cn"
    fi
}

# The pattern SHA256SUMS names the package by, with any version.
asset_pattern() {
    component=$1
    kind=$2
    machine=$3
    suffix=$(edition_suffix "$component")
    case "$kind" in
        macos) echo "neutrino-$component-[0-9][^ ]*-macos-$machine$suffix\\.pkg" ;;
        deb) echo "neutrino-${component}_[0-9][^_ ]*_$machine$suffix\\.deb" ;;
        rpm)
            if [ "$machine" = amd64 ]; then
                rpm_machine=x86_64
            else
                rpm_machine=aarch64
            fi
            echo "neutrino-$component-[0-9][^ ]*-1\\.$rpm_machine$suffix\\.rpm"
            ;;
        arch)
            [ "$machine" = amd64 ] || return 1
            echo "neutrino-$component-[0-9][^ ]*-1-x86_64$suffix\\.pkg\\.tar\\.zst"
            ;;
    esac
}

# The line of SHA256SUMS naming the package, as "<sha256> <name>".
find_asset() {
    sed -n -E "s/^([0-9a-f]{64}) [ *]?($2)\$/\\1 \\2/p" "$1" | head -n 1
}

sha256_of() {
    if command -v sha256sum >/dev/null 2>&1; then
        sha256sum "$1" | cut -d ' ' -f 1
    else
        shasum -a 256 "$1" | cut -d ' ' -f 1
    fi
}

# ---- output ----------------------------------------------------------------

# "[2/6] text ........ value", the dots reaching RESULT_COLUMN.
result_line() {
    dots=$((RESULT_COLUMN - ${#1}))
    [ "$dots" -ge 3 ] || dots=3
    printf '%s %s %s\n' "$1" "$(printf '%*s' "$dots" '' | tr ' ' '.')" "$2"
}

speed_text() {
    awk -v r="$1" 'BEGIN {
        if (r >= 1000000) printf "%.1f MB/s", r / 1000000
        else printf "%d KB/s", r / 1000
    }'
}

seconds_text() {
    awk -v t="${1:-0}" 'BEGIN { printf "%.1f s", t }'
}

megabytes_text() {
    awk -v s="$1" 'BEGIN { printf "%.1f MB", s / 1000000 }'
}

# One line of the download's bar: the share done, the megabytes, the speed,
# and the time left or the tail given.
bar_line() { # done total rate tail
    awk -v d="$1" -v t="$2" -v r="$3" -v tail="$4" -v w="$BAR_WIDTH" 'BEGIN {
        if (t <= 0) t = 1
        filled = int(d / t * w)
        bar = ""
        for (i = 0; i < w; i++) bar = bar (i < filled ? "#" : ".")
        if (r >= 1000000) speed = sprintf("%.1f MB/s", r / 1000000)
        else speed = sprintf("%d KB/s", r / 1000)
        if (tail == "" && r > 0) {
            left = (t - d) / r
            if (left >= 90) tail = sprintf("%d min left", left / 60 + 0.5)
            else tail = sprintf("%d s left", left)
        }
        printf "      [%s] %3d%%  %.1f/%.1f MB  %s  %s", bar, d / t * 100, d / 1000000, t / 1000000, speed, tail
    }'
}

# ---- addresses and sites ---------------------------------------------------

# The host of an address, which names its site to a person.
host_of() {
    echo "$1" | sed -E 's|^[a-z]+://([^/]+).*|\1|'
}

# The port an address connects to.
port_of() {
    case "$(host_of "$1")" in
        *:*) echo "${1#*://*:}" | sed 's|/.*||' ;;
        *)
            case "$1" in
                http:*) echo 80 ;;
                *) echo 443 ;;
            esac
            ;;
    esac
}

# curl's argument that sends an address's host to another IP address.
resolve_to() { # url ip
    resolve_host=$(host_of "$1")
    echo "--resolve ${resolve_host%:*}:$(port_of "$1"):$2"
}

# curl's arguments that send GitHub's file-server names to one IP address,
# on the port of an address of theirs; none for "dns".
file_resolve() { # ip url
    [ "$1" != dns ] || return 0
    file_port=$(port_of "$2")
    for file_name in $GITHUB_FILE_HOSTS; do
        printf -- '--resolve %s:%s:%s ' "$file_name" "$file_port" "$1"
    done
}

# Why curl failed, as every download names it: its exit code, then what it
# wrote out of the HTTP status.
failure_reason() {
    case "$1" in
        6 | 7) echo unreachable ;;
        22) echo "http_$2" ;;
        28) echo "$3" ;;
        33) echo http_200 ;;
        *) echo unreachable ;;
    esac
}

# One field of the site at an index from 1: its files' address with the tag
# in it, or its latest.json's.
site_field() { # index files|latest
    field_index=$1
    field_name=$2
    # shellcheck disable=SC2086
    set -- $RELEASE_SITES
    field_at=1
    while [ "$#" -ge 2 ]; do
        if [ "$field_at" = "$field_index" ]; then
            if [ "$field_name" = files ]; then
                echo "${1%%"{tag}"*}$tag${1#*"{tag}"}"
            else
                echo "$2"
            fi
            return 0
        fi
        field_at=$((field_at + 1))
        shift 2
    done
    return 1
}

site_indexes() {
    # shellcheck disable=SC2086
    set -- $RELEASE_SITES
    awk -v n="$(($# / 2))" 'BEGIN { for (i = 1; i <= n; i++) print i }'
}

# The first site whose files are on GITHUB_HOST, as github_site, and its
# repository as owner/name, as github_repository.
find_github_site() {
    github_site=""
    github_repository=""
    # shellcheck disable=SC2086
    set -- $RELEASE_SITES
    github_at=1
    while [ "$#" -ge 2 ] && [ -z "$github_site" ]; do
        case "$1" in
            http://"$GITHUB_HOST"/*/releases/download/* | https://"$GITHUB_HOST"/*/releases/download/*)
                github_site=$github_at
                github_repository=${1#*://"$GITHUB_HOST"/}
                github_repository=${github_repository%%/releases/download/*}
                ;;
        esac
        github_at=$((github_at + 1))
        shift 2
    done
}

# The name a person reads for a site.
site_name() {
    if [ "$1" = "$github_site" ]; then
        echo GitHub
        return 0
    fi
    name_host=$(host_of "$(site_field "$1" files)")
    if [ "$name_host" = "$CNB_HOST" ]; then
        echo CNB
    else
        echo "$name_host"
    fi
}

# ---- the hosts file --------------------------------------------------------

# The address the hosts file gives a name; nothing unless it is an IPv4
# address.
hosts_address() {
    [ -s "$work/hosts" ] || return 0
    awk -v name="$1" '$2 == name && $1 ~ /^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$/ { print $1; exit }' \
        "$work/hosts"
}

# Read the hosts file, and keep curl's arguments to github.com and to the
# API by its addresses, and the file servers' addresses: DNS, the hosts
# file's, then GITHUB_FILE_ADDRESSES.
read_hosts() {
    hosts_out=$(curl -s --max-time "$HOSTS_WAIT_S" -o "$work/hosts.tmp" \
        -w '%{http_code} %{time_total}' "$HOSTS_URL" 2>/dev/null) || true
    hosts_took=${hosts_out#* }
    [ "${hosts_out%% *}" != 200 ] || mv "$work/hosts.tmp" "$work/hosts"
    page_resolve=""
    api_resolve=""
    page_address=$(hosts_address "$(host_of "$(site_field "$github_site" files)" | sed 's/:.*//')")
    [ -z "$page_address" ] || page_resolve=$(resolve_to "$(site_field "$github_site" files)" "$page_address")
    api_address=$(hosts_address "$(host_of "$GITHUB_API" | sed 's/:.*//')")
    [ -z "$api_address" ] || api_resolve=$(resolve_to "$GITHUB_API" "$api_address")
    hosts_file_address=$(hosts_address "$HOSTS_FILE_NAME")
    file_addresses=dns
    for file_address in $hosts_file_address $GITHUB_FILE_ADDRESSES; do
        case " $file_addresses " in
            *" $file_address "*) ;;
            *) file_addresses="$file_addresses $file_address" ;;
        esac
    done
}

# ---- the latest release ----------------------------------------------------

# Read one address in the background into $work/latest/<way>.json, leaving
# "<http code> <seconds> <curl code>" in <way>.out when it ends.
read_in_background() { # way url curl arguments...
    reading_way=$1
    reading_url=$2
    shift 2
    (
        reading_code=0
        reading_out=$(curl -fsSL --max-time "$LATEST_WAIT_S" "$@" \
            -o "$work/latest/$reading_way.tmp" -w '%{http_code} %{time_total}' \
            "$reading_url" 2>/dev/null) || reading_code=$?
        [ "$reading_code" != 0 ] || mv "$work/latest/$reading_way.tmp" "$work/latest/$reading_way.json"
        echo "${reading_out:-000 0} $reading_code" >"$work/latest/$reading_way.part"
        mv "$work/latest/$reading_way.part" "$work/latest/$reading_way.out"
    ) &
}

# GitHub's API listing of the release, read through DNS and through the
# hosts file's address.
read_listing() { # path
    read_in_background api "$GITHUB_API/$github_repository/releases/$1"
    # shellcheck disable=SC2086
    [ -z "$api_resolve" ] || read_in_background apih "$GITHUB_API/$github_repository/releases/$1" $api_resolve
}

# The tag one answer names: latest.json's tag, or the listing's tag_name.
tag_in() { # way
    case "$1" in
        api*) tr ',' '\n' <"$work/latest/$1.json" \
            | sed -n -E 's/.*"tag_name"[[:space:]]*:[[:space:]]*"([^"]+)".*/\1/p' | head -n 1 ;;
        *) sed -n -E 's/.*"tag"[[:space:]]*:[[:space:]]*"([^"]+)".*/\1/p' "$work/latest/$1.json" | head -n 1 ;;
    esac
}

# The latest release's tag, as tag: every site's latest.json and GitHub's
# listing read at once, and the fastest answer naming a tag taken. Leaves
# the way it came by in tag_way and its seconds in tag_took.
latest_tag() {
    readers=0
    for index in $(site_indexes); do
        read_in_background "s$index" "$(site_field "$index" latest)"
        readers=$((readers + 1))
    done
    if [ -n "$github_site" ]; then
        if [ -n "$page_resolve" ]; then
            # shellcheck disable=SC2046,SC2086
            read_in_background "s${github_site}h" "$(site_field "$github_site" latest)" $page_resolve \
                $(file_resolve "${hosts_file_address:-dns}" "$(site_field "$github_site" latest)")
            readers=$((readers + 1))
        fi
        read_listing latest
        readers=$((readers + 1))
        [ -z "$api_resolve" ] || readers=$((readers + 1))
    fi
    waited=0
    tag=""
    while :; do
        found=""
        for answer in "$work"/latest/*.json; do
            [ -s "$answer" ] || continue
            [ -s "${answer%.json}.out" ] || continue
            way=${answer##*/}
            way=${way%.json}
            named=$(tag_in "$way")
            [ -n "$named" ] || continue
            read -r _status seconds _code <"$work/latest/$way.out"
            found="$found$seconds $way $named
"
        done
        if [ -n "$found" ]; then
            fastest=$(printf '%s' "$found" | sort -n | head -n 1)
            tag_took=${fastest%% *}
            fastest=${fastest#* }
            tag_way=${fastest%% *}
            tag=${fastest#* }
            return 0
        fi
        # shellcheck disable=SC2012
        [ "$(ls "$work"/latest/*.out 2>/dev/null | wc -l | tr -d ' ')" -lt "$readers" ] || break
        [ "$waited" -lt $((LATEST_WAIT_S * 5 + 10)) ] || break
        sleep 0.2
        waited=$((waited + 1))
    done
    reasons=""
    for index in $(site_indexes); do
        reason="timeout"
        if [ -s "$work/latest/s$index.out" ]; then
            read -r status _seconds code <"$work/latest/s$index.out"
            if [ "$code" = 0 ]; then
                reason=no_tag
            else
                reason=$(failure_reason "$code" "$status" timeout)
            fi
        fi
        reasons="$reasons, $(host_of "$(site_field "$index" latest)") ($reason)"
    done
    fail "No release site named the latest release: ${reasons#, }."
}

# The site an answer of latest_tag came from, as a person reads it.
way_text() {
    case "$1" in
        api*) host_of "$GITHUB_API" | sed 's/:.*//' ;;
        s*h) host_of "$(site_field "$github_site" files)" | sed 's/:.*//' ;;
        *) site_name "${1#s}" ;;
    esac
}

# ---- GitHub's signed addresses ---------------------------------------------

# The API's id of one file of the release, from a listing that names the
# tag; nothing without one.
asset_id() {
    for listing in "$work"/latest/api.json "$work"/latest/apih.json; do
        [ -s "$listing" ] || continue
        tr ',' '\n' <"$listing" | grep -Eq "\"tag_name\": *\"$tag\"" || continue
        tr ',' '\n' <"$listing" | awk -v name="$1" '
            /"url": *"[^"]*\/releases\/assets\/[0-9]+"/ {
                id = $0
                sub(/.*\/assets\//, "", id)
                sub(/".*/, "", id)
            }
            /"name": *"/ {
                found = $0
                sub(/.*"name": *"/, "", found)
                sub(/".*/, "", found)
                if (found == name && id != "") { print id; exit }
            }'
        return 0
    done
}

# The signed address GitHub sends a release file to, printed: asked of the
# site and, once the listing names the file, of the API, each through DNS
# and through the hosts file's address, all at once, again every
# LINK_TRY_S seconds until wait_s is over; the first answer is taken. Leaves
# the way that answered in $work/link/way and the seconds it took in
# $work/link/took. A round in which every way answered 404 ends it, with
# http_404 in $work/link/reason.
github_link() { # name wait_s
    rm -rf "$work/link"
    mkdir "$work/link"
    link_id=$(asset_id "$1")
    link_fifths=0
    link_round=0
    while [ "$link_fifths" -lt $(($2 * 5)) ]; do
        link_round=$((link_round + 1))
        [ -n "$link_id" ] || link_id=$(asset_id "$1")
        link_asked=0
        for link_way in page page-hosts api api-hosts; do
            link_url="$(site_field "$github_site" files)$1"
            link_resolve=""
            link_header=""
            case "$link_way" in
                api*)
                    [ -n "$link_id" ] || continue
                    link_url="$GITHUB_API/$github_repository/releases/assets/$link_id"
                    link_header="-H Accept:application/octet-stream"
                    ;;
            esac
            case "$link_way" in
                page-hosts) link_resolve=$page_resolve ;;
                api-hosts) link_resolve=$api_resolve ;;
            esac
            case "$link_way" in
                *-hosts) [ -n "$link_resolve" ] || continue ;;
            esac
            link_asked=$((link_asked + 1))
            (
                # shellcheck disable=SC2086
                link_out=$(curl -s -o /dev/null --connect-timeout "$CONNECT_S" --max-time "$LINK_TRY_S" \
                    $link_resolve $link_header -w '%{http_code} %{redirect_url}' "$link_url" 2>/dev/null) || true
                echo "${link_out:-000}" >"$work/link/$link_round.$link_way.part"
                mv "$work/link/$link_round.$link_way.part" "$work/link/$link_round.$link_way.out"
            ) &
        done
        link_waited=0
        while [ "$link_waited" -lt $((LINK_TRY_S * 5)) ] && [ "$link_fifths" -lt $(($2 * 5)) ]; do
            link_done=0
            link_missing=0
            for link_answer in "$work/link/$link_round".*.out; do
                [ -s "$link_answer" ] || continue
                link_done=$((link_done + 1))
                read -r link_code link_location <"$link_answer" || link_location=""
                if [ -n "$link_location" ]; then
                    link_way=${link_answer##*/}
                    link_way=${link_way#*.}
                    echo "${link_way%.out}" >"$work/link/way"
                    awk -v f="$link_fifths" 'BEGIN { print f / 5 }' >"$work/link/took"
                    echo "$link_location"
                    return 0
                fi
                [ "$link_code" != 404 ] || link_missing=$((link_missing + 1))
            done
            if [ "$link_done" = "$link_asked" ] && [ "$link_missing" -gt 0 ]; then
                echo http_404 >"$work/link/reason"
                return 1
            fi
            [ "$link_done" != "$link_asked" ] || break
            sleep 0.2
            link_waited=$((link_waited + 1))
            link_fifths=$((link_fifths + 1))
        done
    done
    echo timeout >"$work/link/reason"
    return 1
}

link_text() {
    case "$(cat "$work/link/way" 2>/dev/null)" in
        api*) host_of "$GITHUB_API" | sed 's/:.*//' ;;
        *) host_of "$(site_field "$github_site" files)" | sed 's/:.*//' ;;
    esac
}

# ---- small files -----------------------------------------------------------

# Download one small file from one site into a path. Leaves why it failed
# in $work/small.reason.
fetch_small() { # index name target wait_s
    if [ "$1" = "$github_site" ]; then
        if ! small_url=$(github_link "$2" "$4"); then
            cat "$work/link/reason" >"$work/small.reason"
            return 1
        fi
        small_try=0
        while [ "$small_try" -lt "$SMALL_TRIES" ]; do
            small_address=$(echo "$file_addresses" | awk -v turn="$small_try" '{ print $(turn % NF + 1) }')
            small_code=0
            # shellcheck disable=SC2046
            small_status=$(curl -fsSL --connect-timeout "$CONNECT_S" --max-time 30 \
                $(file_resolve "$small_address" "$small_url") -o "$3" -w '%{http_code}' \
                "$small_url" 2>/dev/null) || small_code=$?
            [ "$small_code" != 0 ] || return 0
            small_try=$((small_try + 1))
        done
    else
        small_code=0
        small_status=$(curl -fsSL --connect-timeout "$CONNECT_S" --speed-limit 1 --speed-time "$STALL_S" \
            -o "$3" -w '%{http_code}' "$(site_field "$1" files)$2" 2>/dev/null) || small_code=$?
        [ "$small_code" != 0 ] || return 0
    fi
    failure_reason "$small_code" "$small_status" stalled >"$work/small.reason"
    return 1
}

# SHA256SUMS from the site whose answer named the tag, then from the others
# in order. Leaves the site in sums_site.
fetch_sums() {
    sums_first=""
    case "${tag_way:-}" in
        api*) sums_first=$github_site ;;
        s*) sums_first=${tag_way#s}
            sums_first=${sums_first%h} ;;
    esac
    set --
    [ -z "$sums_first" ] || set -- "$sums_first"
    for index in $(site_indexes); do
        [ "$index" = "$sums_first" ] || set -- "$@" "$index"
    done
    : >"$work/reasons"
    while [ "$#" -gt 0 ]; do
        wait_s=$((LINK_TRY_S * 2))
        [ "$#" -gt 1 ] || wait_s=$LINK_WAIT_S
        if fetch_small "$1" SHA256SUMS "$work/SHA256SUMS" "$wait_s"; then
            sums_site=$1
            return 0
        fi
        echo "$(host_of "$(site_field "$1" files)") ($(cat "$work/small.reason"))" >>"$work/reasons"
        shift
    done
    fail "No release site served SHA256SUMS: $(paste -s -d ',' "$work/reasons" | sed 's/,/, /g')."
}

# ---- the test --------------------------------------------------------------

# The size a file's answer headers give: a range's total, else the length
# of a whole answer.
size_in() { # headers
    tr -d '\r' <"$1" 2>/dev/null | awk '
        /^HTTP/ { code = $2; range = ""; length_ = "" }
        tolower($1) == "content-range:" { split($3, part, "/"); range = part[2] }
        tolower($1) == "content-length:" { length_ = $2 }
        END {
            if (range != "") print range
            else if (code == 200 && length_ != "") print length_
        }'
}

# Test every site with the file for TEST_S seconds in all: two ranged
# connections to a site, and for the GitHub site its signed address, then
# one ranged connection to each file-server address. Writes, one line per
# site in $work/test/result, "<index> answered|late|failed <speed>
# <fastest connection's speed> <size> <reason>", and the site order to
# download from in $work/order: the answered by speed, then the late.
test_sites() { # name
    rm -rf "$work/test"
    mkdir "$work/test"
    samples=""
    for index in $(site_indexes); do
        [ "$index" != "$github_site" ] || continue
        for connection in 1 2; do
            first=$(((connection - 1) * SAMPLE_BYTES))
            (
                sample_code=0
                sample_out=$(curl -s -L -o /dev/null -D "$work/test/s.$index.$connection.head" \
                    -r "$first-$((first + SAMPLE_BYTES - 1))" --max-time "$TEST_S" \
                    -w '%{http_code} %{size_download} %{time_total}' \
                    "$(site_field "$index" files)$1" 2>/dev/null) || sample_code=$?
                echo "${sample_out:-000 0 0} $sample_code" >"$work/test/s.$index.$connection"
            ) &
            samples="$samples $!"
        done
    done
    github_url=""
    github_answered=""
    if [ -n "$github_site" ]; then
        if github_url=$(github_link "$1" "$TEST_S"); then
            left=$(awk -v t="$TEST_S" -v f="$(cat "$work/link/took")" 'BEGIN { l = t - f; print (l < 1 ? 1 : l) }')
            number=0
            for address in $file_addresses; do
                number=$((number + 1))
                (
                    sample_code=0
                    # shellcheck disable=SC2046
                    sample_out=$(curl -s -o /dev/null -D "$work/test/g.$number.head" \
                        -r "0-$((SAMPLE_BYTES - 1))" --max-time "$left" \
                        $(file_resolve "$address" "$github_url") \
                        -w '%{http_code} %{size_download} %{time_total}' "$github_url" 2>/dev/null) \
                        || sample_code=$?
                    echo "${sample_out:-000 0 0} $sample_code $address" >"$work/test/g.$number"
                ) &
                samples="$samples $!"
            done
        else
            github_url=""
        fi
    fi
    # shellcheck disable=SC2086
    [ -z "$samples" ] || wait $samples || true
    : >"$work/test/result"
    for index in $(site_indexes); do
        if [ "$index" = "$github_site" ]; then
            sample_files="$work/test/g.[0-9] $work/test/g.[0-9][0-9]"
        else
            sample_files="$work/test/s.$index.?"
        fi
        # shellcheck disable=SC2086
        cat $sample_files 2>/dev/null | awk '
            NR == 1 { status = $1; code = $4 }
            ($1 == 206 || $1 == 200) && $2 > 0 && $3 > 0 {
                speed += $2 / $3
                if ($2 / $3 > best) best = $2 / $3
            }
            $1 == "000" && $4 == 28 { late = 1 }
            END {
                if (speed > 0) printf "answered %d %d\n", speed, best
                else if (late || NR == 0) printf "late 0 0\n"
                else if (status != "000") printf "failed 0 0 http_%s\n", status
                else printf "failed 0 0 code_%s\n", code
            }' >"$work/test/verdict"
        read -r state speed best reason <"$work/test/verdict"
        case "$reason" in
            code_*) reason=$(failure_reason "${reason#code_}" 000 timeout) ;;
        esac
        size=""
        if [ "$index" = "$github_site" ]; then
            if [ -z "$github_url" ]; then
                if [ "$(cat "$work/link/reason" 2>/dev/null)" = http_404 ]; then
                    state=failed
                    reason=http_404
                else
                    state=late
                fi
            fi
            for head in "$work"/test/g.*.head; do
                [ -n "$size" ] || size=$(size_in "$head")
            done
            github_answered=$(cat "$work"/test/g.[0-9] "$work"/test/g.[0-9][0-9] 2>/dev/null \
                | awk '$1 == 206 && $2 > 0 { print $2, $5 }' | sort -rn | awk '{ printf "%s ", $2 }')
        else
            size=$(size_in "$work/test/s.$index.1.head")
        fi
        echo "$index $state $speed $best ${size:-0} $reason" >>"$work/test/result"
    done
    {
        awk '$2 == "answered" { print $3, $1 }' "$work/test/result" | sort -rn | awk '{ print $2 }'
        awk '$2 == "late" { print $1 }' "$work/test/result"
    } >"$work/order"
}

# What the test measured, one line per site.
show_test() {
    while read -r index state speed _best _size reason; do
        label=$(site_name "$index")
        case "$state" in
            answered) text=$(speed_text "$speed") ;;
            late) text="no answer" ;;
            *) text=$reason ;;
        esac
        if [ "$index" = "$github_site" ] && [ -n "$github_url" ]; then
            # shellcheck disable=SC2086
            set -- $github_answered
            answered_count=$#
            # shellcheck disable=SC2086
            set -- $file_addresses
            if [ "$state" = answered ]; then
                text="$text  (link from $(link_text), $answered_count of $# addresses answered)"
            else
                text="no data yet  (link from $(link_text))"
            fi
        fi
        printf '      %-8s %s\n' "$label" "$text"
    done <"$work/test/result"
}

# ---- the download ----------------------------------------------------------

# The bytes of the download so far.
received() {
    if [ "$connections" -gt 1 ]; then
        wc -c "$work"/parts/p.?????? "$work"/parts/p.??????.tmp "$work"/parts/p.??????.next 2>/dev/null \
            | awk 'END { print $1 + 0 }'
    else
        wc -c 2>/dev/null <"$target" | awk '{ print $1 + 0 } END { if (!NR) print 0 }'
    fi
}

# Close each connection that received less than a floor, in bytes a
# second, since the last look LOOK_S seconds ago; its range goes on from
# where it stopped.
close_slow() { # floor
    slow_floor=$1
    [ "$slow_floor" -ge "$SLOW_FLOOR_BYTES" ] || slow_floor=$SLOW_FLOOR_BYTES
    mkdir -p "$work/watch"
    for pid_file in "$work"/parts/p.*.pid; do
        [ -e "$pid_file" ] || continue
        next=${pid_file%.pid}.next
        note="$work/watch/${pid_file##*/}"
        has=$(wc -c 2>/dev/null <"$next" | tr -d ' ') || has=0
        had=$(cat "$note" 2>/dev/null) || had=-1
        echo "${has:-0}" >"$note"
        [ "$had" -ge 0 ] || continue
        [ "${has:-0}" -ge "$had" ] || continue
        if [ $(((has - had) / LOOK_S)) -lt "$slow_floor" ]; then
            kill "$(cat "$pid_file" 2>/dev/null)" 2>/dev/null && echo closed >>"$work/parts/again"
            rm -f "$note"
        fi
    done
}

# Draw the bar while a download runs: in place on a terminal, one line for
# each tenth otherwise. Closes slow connections and asks GitHub for a new
# signed address when a range asks for one.
show_progress() { # pid size
    seen=0
    before_1=0
    before_2=0
    before_3=0
    ticks=0
    tenth=0
    while kill -0 "$1" 2>/dev/null; do
        sleep 0.2
        ticks=$((ticks + 1))
        [ $((ticks % 5)) = 0 ] || continue
        seconds=$((ticks / 5))
        now=$(received)
        [ "$now" -le "$seen" ] || seen=$now
        span=$seconds
        [ "$span" -le 3 ] || span=3
        rate=$(((seen - before_3) / span))
        before_3=$before_2
        before_2=$before_1
        before_1=$seen
        if [ "$connections" -gt 1 ]; then
            if [ $((seconds % LOOK_S)) = 0 ]; then
                close_slow "$((seen * SLOW_PERCENT / (seconds * connections * 100)))"
            fi
            if [ -e "$work/parts/relink" ] && [ "$site" = "$github_site" ]; then
                rm -f "$work/parts/relink"
                if fresh=$(github_link "$name" "$LINK_TRY_S"); then
                    echo "$fresh" >"$work/url.part"
                    mv "$work/url.part" "$work/url"
                fi
            fi
        fi
        if [ -n "$is_terminal" ]; then
            printf '\r%s\033[K' "$(bar_line "$seen" "$2" "$rate" "")"
        elif [ $((seen * 10 / $2)) -gt "$tenth" ] && [ "$seen" -lt "$2" ]; then
            tenth=$((seen * 10 / $2))
            bar_line "$seen" "$2" "$rate" ""
            echo
        fi
    done
}

# One range of a download, run by xargs CONNECTIONS at a time: asked again
# from the byte it stopped at, on the next address, when its connection
# fails or is closed. An answer that ignores the range or names no file
# stops the site with its reason; a 401 or 403 from GitHub asks for a new
# signed address.
write_range_script() {
    cat >"$work/range.sh" <<'RANGE'
#!/bin/sh
index=$1
part=$(printf '%s/p.%06d' "$R_PARTS" "$index")
[ ! -e "$part" ] || exit 0
first=$((index * R_RANGE))
last=$((first + R_RANGE - 1))
[ "$last" -lt "$R_SIZE" ] || last=$((R_SIZE - 1))
: >"$part.tmp"
have=0
tries=0
asked=0
while [ "$tries" -lt "$R_TRIES" ]; do
    [ -d "$R_PARTS" ] && [ ! -e "$R_PARTS/stop" ] || exit 0
    resolve=""
    address=$(echo "$R_ADDRESSES" | awk -v turn="$((index + asked))" '{ print $(turn % NF + 1) }')
    if [ -n "$address" ] && [ "$address" != dns ]; then
        for name in $R_FILE_HOSTS; do
            resolve="$resolve --resolve $name:$R_PORT:$address"
        done
    fi
    asked=$((asked + 1))
    # shellcheck disable=SC2086
    curl -s -N -L -o "$part.next" -D "$part.head" -r "$((first + have))-$last" \
        --connect-timeout "$R_CONNECT_S" --speed-limit "$R_FLOOR" --speed-time "$R_LOOK_S" \
        $resolve "$(cat "$R_URL")" 2>/dev/null &
    echo "$!" >"$part.pid"
    wait "$!"
    rm -f "$part.pid"
    code=$(tr -d '\r' <"$part.head" 2>/dev/null | awk '/^HTTP/ { code = $2 } END { print code }')
    rm -f "$part.head"
    before=$have
    if [ "$code" = 206 ] && [ -s "$part.next" ]; then
        cat "$part.next" >>"$part.tmp"
        have=$(wc -c <"$part.tmp" | tr -d ' ')
    fi
    rm -f "$part.next"
    if [ "$have" = "$((last - first + 1))" ]; then
        mv "$part.tmp" "$part"
        exit 0
    fi
    [ "$have" = "$before" ] || tries=-1
    echo "${code:-000}" >>"$R_PARTS/again"
    case "$code" in
        200 | 404 | 410 | 416)
            echo "http_$code" >>"$R_PARTS/reason"
            : >"$R_PARTS/stop"
            exit 0
            ;;
        401 | 403)
            if [ -z "$R_IS_GITHUB" ]; then
                echo "http_$code" >>"$R_PARTS/reason"
                : >"$R_PARTS/stop"
                exit 0
            fi
            : >"$R_PARTS/relink"
            sleep 2
            ;;
    esac
    tries=$((tries + 1))
done
echo stalled >>"$R_PARTS/reason"
: >"$R_PARTS/stop"
RANGE
}

# Download over CONNECTIONS connections, the ranges spread over the
# addresses given. Keeps the ranges already whole from an earlier site, and
# leaves why it failed in $work/download.reason.
download_ranges() { # url size addresses
    range=$((($2) / (CONNECTIONS * RANGES_PER_CONNECTION)))
    [ "$range" -ge "$RANGE_MIN_BYTES" ] || range=$RANGE_MIN_BYTES
    [ "$range" -le "$RANGE_MAX_BYTES" ] || range=$RANGE_MAX_BYTES
    mkdir -p "$work/parts"
    rm -f "$work"/parts/stop "$work"/parts/reason "$work"/parts/relink "$work"/parts/*.tmp "$work"/parts/*.next
    echo "$1" >"$work/url"
    R_RANGE=$range R_SIZE=$2 R_PARTS="$work/parts" R_TRIES=$RANGE_TRIES \
        R_CONNECT_S=$CONNECT_S R_FLOOR=$SLOW_FLOOR_BYTES R_LOOK_S=$LOOK_S \
        R_URL="$work/url" R_ADDRESSES=$3 R_FILE_HOSTS=$GITHUB_FILE_HOSTS R_PORT=$(port_of "$1") \
        R_IS_GITHUB=""
    [ "$site" != "$github_site" ] || R_IS_GITHUB=1
    export R_RANGE R_SIZE R_PARTS R_TRIES R_CONNECT_S R_FLOOR R_LOOK_S R_URL R_ADDRESSES R_FILE_HOSTS R_PORT R_IS_GITHUB
    awk -v n="$((($2 + range - 1) / range))" 'BEGIN { for (i = 0; i < n; i++) print i }' \
        | xargs -P "$CONNECTIONS" -n 1 sh "$work/range.sh" 2>/dev/null &
    download_pid=$!
    show_progress "$download_pid" "$2"
    wait "$download_pid" || true
    download_pid=""
    if [ -e "$work/parts/stop" ]; then
        head -n 1 "$work/parts/reason" >"$work/download.reason" 2>/dev/null || echo stalled >"$work/download.reason"
        return 1
    fi
    cat "$work"/parts/p.?????? >"$target"
    rm -rf "$work/parts"
}

# Download over one connection, from where an earlier site stopped. Leaves
# why it failed in $work/download.reason.
download_whole() { # url curl arguments...
    whole_url=$1
    shift
    (
        whole_code=0
        whole_status=$(curl -fsSL -C - --connect-timeout "$CONNECT_S" --speed-limit 1 --speed-time "$STALL_S" \
            "$@" -o "$target" -w '%{http_code}' "$whole_url" 2>/dev/null) || whole_code=$?
        echo "$whole_code ${whole_status:-000}" >"$work/whole"
    ) &
    download_pid=$!
    show_progress "$download_pid" "$size"
    wait "$download_pid" || true
    download_pid=""
    read -r whole_code whole_status <"$work/whole"
    [ "$whole_code" != 0 ] || return 0
    failure_reason "$whole_code" "$whole_status" stalled >"$work/download.reason"
    return 1
}

# Stop the ranges of a download that is cut short.
stop_download() {
    [ -d "$work/parts" ] || return 0
    : >"$work/parts/stop"
    for pid_file in "$work"/parts/*.pid; do
        [ -e "$pid_file" ] || continue
        kill "$(cat "$pid_file" 2>/dev/null)" 2>/dev/null || true
    done
}

# Download the package from the sites in the test's order, each moving to
# the next on a failure or other bytes, and check it against its digest.
# Stops the script, naming each site and why it failed, when no site serves
# it.
fetch_package() { # name sha256 step
    name=$1
    expected_sum=$2
    download_step=$3
    target="$work/$1"
    : >"$work/reasons"
    awk '$2 == "failed" { print $1, $6 }' "$work/test/result" | while read -r failed_site failed_reason; do
        echo "$(host_of "$(site_field "$failed_site" files)") ($failed_reason)" >>"$work/reasons"
    done
    is_terminal=""
    [ ! -t 1 ] || is_terminal=1
    [ -e "$work/range.sh" ] || write_range_script
    is_first=1
    mode=""
    while read -r site <&3; do
        site_text=$(site_name "$site")
        host=$(host_of "$(site_field "$site" files)")
        best=$(awk -v i="$site" '$1 == i { print $4 }' "$work/test/result")
        size=$(awk -v i="$site" '$1 == i { print $5 }' "$work/test/result")
        connections=1
        [ "$best" -ge "$PARALLEL_BELOW" ] || connections=$CONNECTIONS
        addresses=""
        best_address=dns
        if [ "$site" = "$github_site" ]; then
            url=$github_url
            if [ -z "$url" ]; then
                echo "      GitHub is asked again for up to $LINK_WAIT_S s"
                if ! url=$(github_link "$name" "$LINK_WAIT_S"); then
                    echo "$host ($(cat "$work/link/reason"))" >>"$work/reasons"
                    continue
                fi
                github_url=$url
            fi
            addresses=$file_addresses
            answered_addresses=""
            for answered_address in $github_answered; do
                [ "$answered_address" = dns ] \
                    || answered_addresses="$answered_addresses${answered_addresses:+ }$answered_address"
            done
            case "$answered_addresses" in
                *" "*) addresses=$answered_addresses ;;
            esac
            # shellcheck disable=SC2086
            set -- $github_answered
            [ "$#" = 0 ] || best_address=$1
        else
            url="$(site_field "$site" files)$name"
        fi
        if [ "$size" = 0 ]; then
            size_code=0
            # shellcheck disable=SC2046
            curl -s -L -o /dev/null -D "$work/size.head" -r 0-0 --connect-timeout "$CONNECT_S" --max-time 15 \
                $(file_resolve "$best_address" "$url") "$url" \
                2>/dev/null || size_code=$?
            size=$(size_in "$work/size.head")
            if [ -z "$size" ]; then
                echo "$host ($(failure_reason "$size_code" "$(awk '/^HTTP/ { c = $2 } END { print c }' "$work/size.head" 2>/dev/null)" timeout))" \
                    >>"$work/reasons"
                continue
            fi
        fi
        using=""
        [ "$connections" -le 1 ] || using=", $connections connections"
        if [ -n "$is_first" ]; then
            echo "[$download_step/$steps] Downloading $name ($(megabytes_text "$size")) from $site_text$using"
            is_first=""
        else
            echo "      Going on from $site_text$using"
        fi
        if [ "$connections" -gt 1 ]; then
            [ "$mode" = ranges ] || rm -rf "$target" "$work/parts"
            mode=ranges
        else
            [ "$mode" = whole ] || rm -rf "$target" "$work/parts"
            mode=whole
        fi
        started=$(date +%s)
        is_whole=1
        if [ "$connections" -gt 1 ]; then
            download_ranges "$url" "$size" "$addresses" || is_whole=""
        else
            # shellcheck disable=SC2046
            download_whole "$url" $(file_resolve "$best_address" "$url") \
                || is_whole=""
        fi
        if [ -z "$is_whole" ]; then
            reason=$(cat "$work/download.reason")
            [ -z "$is_terminal" ] || printf '\r\033[K'
            echo "      $site_text stopped: $reason"
            echo "$host ($reason)" >>"$work/reasons"
            continue
        fi
        if [ -n "$expected_sum" ] && [ "$(sha256_of "$target")" != "$expected_sum" ]; then
            [ -z "$is_terminal" ] || printf '\r\033[K'
            echo "      $site_text sent other bytes"
            echo "$host (digest_mismatch)" >>"$work/reasons"
            rm -rf "$target" "$work/parts"
            mode=""
            continue
        fi
        took=$(($(date +%s) - started))
        [ "$took" -gt 0 ] || took=1
        if [ "$took" -ge 90 ]; then
            took_text="$((took / 60)) min $((took % 60)) s"
        else
            took_text="$took s"
        fi
        [ -z "$is_terminal" ] || printf '\r'
        bar_line "$size" "$size" "$((size / took))" "$took_text"
        [ -z "$is_terminal" ] || printf '\033[K'
        echo
        return 0
    done 3<"$work/order"
    fail "No release site served $name: $(paste -s -d ',' "$work/reasons" | sed 's/,/, /g')."
}

# Ask for the sudo password once unless sudo already runs a command without
# one, and keep the ticket fresh in the background while the script runs by
# running a command, which an account without a password also may. Prints
# the keeper's pid; nothing when run as root.
hold_root() {
    [ -n "$1" ] || return 0
    command -v sudo >/dev/null 2>&1 \
        || fail "Run this as root, or install sudo first."
    if ! sudo -n true 2>/dev/null; then
        echo "Neutrino asks for administrator rights once, to $3." >&2
        sudo -v || fail "sudo did not grant administrator rights; nothing was $4."
    fi
    (
        while sleep 30 && kill -0 "$2" 2>/dev/null; do
            sudo -n true 2>/dev/null || exit 0
        done
    ) </dev/null >/dev/null 2>&1 &
    echo "$!"
}

# Whether the hub on this machine has been set up: its panel settings hold a
# password hash, which is any value but the example's placeholder.
hub_is_set_up() {
    $as_root ${as_root:+-n} grep -Eq '"admin_password_hash"[[:space:]]*:[[:space:]]*"[^"]' "$1" 2>/dev/null \
        && ! $as_root ${as_root:+-n} grep -Eq '"admin_password_hash"[[:space:]]*:[[:space:]]*"PLACEHOLDER' "$1" 2>/dev/null
}

# The home of the person running the script, also when it runs through
# sudo.
person_home() {
    if [ "$(id -u)" != 0 ] || [ -z "${SUDO_USER:-}" ]; then
        echo "$HOME"
    elif command -v getent >/dev/null 2>&1; then
        getent passwd "$SUDO_USER" | cut -d: -f6
    else
        dscl . -read "/Users/$SUDO_USER" NFSHomeDirectory 2>/dev/null \
            | sed -n 's/^NFSHomeDirectory: //p'
    fi
}

# Whether the person running the script holds a client binding. A binding of
# 0.5 holds no hub key and counts as none.
is_client_bound() {
    home=$(person_home)
    [ -n "$home" ] || return 1
    if [ "$1" = macos ]; then
        bindings="$home/$CLIENT_BINDINGS_MACOS"
    elif [ -n "${XDG_CONFIG_HOME:-}" ] && [ -z "${SUDO_USER:-}" ]; then
        bindings="$XDG_CONFIG_HOME/${CLIENT_BINDINGS_LINUX#.config/}"
    else
        bindings="$home/$CLIENT_BINDINGS_LINUX"
    fi
    grep -Eq '"token"[[:space:]]*:[[:space:]]*"[^"]' "$bindings" 2>/dev/null \
        && grep -Eq '"hub_key"[[:space:]]*:[[:space:]]*"[^"]' "$bindings" 2>/dev/null
}

# ---- uninstall -------------------------------------------------------------

# Whether a component's package is on this machine.
is_installed() { # kind component
    case "$1" in
        deb) dpkg-query -W -f='${Status}' "neutrino-$2" 2>/dev/null | grep -q 'install ok installed' ;;
        rpm) rpm -q "neutrino-$2" >/dev/null 2>&1 ;;
        arch) pacman -Q "neutrino-$2" >/dev/null 2>&1 ;;
        macos)
            case "$2" in
                hub) [ -d "$MACOS_HUB_APP" ] || [ -e "$MACOS_HUB_UNIT" ] ;;
                agent) [ -e "$MACOS_AGENT_COMMAND" ] || [ -d "$MACOS_AGENT_TREE/app" ] ;;
                client) [ -d "$MACOS_CLIENT_APP" ] ;;
            esac
            ;;
    esac
}

# What a removal takes away and what it keeps, as one line.
removal_text() { # kind component
    case "$1-$2" in
        *-hub) echo "the network is handed back and the program goes; its configuration and state stay" ;;
        *-agent) echo "the program and its service go; its configuration, shares, accounts and the apps' data stay" ;;
        *-client) echo "the program goes; the hubs each account joined stay" ;;
    esac
}

# Remove one package: with the package manager on Linux, and on macOS with
# nhub reset network and the commands the uninstall page gives for the hub,
# nagent service uninstall for the agent, and the page's commands for the
# client, then the package's receipt forgotten; each keeps its
# configuration.
remove_package() { # kind component
    case "$1" in
        deb)
            wait_for_package_manager deb
            $as_root env LC_ALL=C DEBIAN_FRONTEND=noninteractive apt-get remove -y \
                -o DPkg::Lock::Timeout="$LOCK_WAIT_S" "neutrino-$2"
            ;;
        rpm) run_dnf remove -y "neutrino-$2" ;;
        arch)
            wait_for_pacman
            $as_root pacman -R --noconfirm "neutrino-$2"
            ;;
        macos)
            case "$2" in
                hub)
                    if [ -x "$HUB_COMMAND_MACOS" ]; then
                        $as_root "$HUB_COMMAND_MACOS" reset network --yes || return
                    fi
                    $as_root launchctl bootout "$MACOS_HUB_JOB" 2>/dev/null || true
                    $as_root rm -rf "$MACOS_HUB_TREE" "$MACOS_HUB_APP"
                    $as_root rm -f "$MACOS_HUB_UNIT" "$HUB_COMMAND_MACOS"
                    ;;
                agent)
                    if [ -x "$MACOS_AGENT_COMMAND" ]; then
                        $as_root "$MACOS_AGENT_COMMAND" service uninstall --yes || return
                    else
                        $as_root rm -rf "$MACOS_AGENT_TREE/app"
                    fi
                    ;;
                client)
                    $as_root launchctl bootout "$MACOS_CLIENT_JOB" 2>/dev/null || true
                    # shellcheck disable=SC2086
                    $as_root rm -f $MACOS_CLIENT_UNITS "$MACOS_CLIENT_COMMAND"
                    $as_root rm -rf "$MACOS_CLIENT_APP"
                    ;;
            esac
            $as_root pkgutil --forget "$MACOS_RECEIPT_PREFIX$2" >/dev/null 2>&1 || true
            ;;
    esac
}

# Remove the Neutrino packages this machine holds, or the one named: list
# them, ask once unless told yes, then remove them in UNINSTALL_ORDER.
uninstall() { # component is_yes
    case "$1" in
        "" | hub | agent | client) ;;
        *) fail "Name hub, agent or client to remove, not $1." ;;
    esac
    case "$(uname -s)" in
        Darwin) kind=macos ;;
        Linux)
            kind=$(linux_family "$OS_RELEASE") \
                || fail "No Neutrino package is published for this Linux distribution."
            ;;
        *) fail "No Neutrino package is published for $(uname -s)." ;;
    esac
    found=""
    for component in $UNINSTALL_ORDER; do
        [ -z "$1" ] || [ "$1" = "$component" ] || continue
        ! is_installed "$kind" "$component" || found="$found $component"
    done
    if [ -z "$found" ]; then
        [ -z "$1" ] || fail "The Neutrino $1 is not installed here."
        fail "No Neutrino package is installed here."
    fi
    echo "Neutrino packages on this machine:"
    for component in $found; do
        printf '  %-16s %s\n' "neutrino-$component" "$(removal_text "$kind" "$component")"
    done
    if [ -z "$2" ]; then
        (: </dev/tty) 2>/dev/null \
            || fail "There is no terminal to answer on; nothing was removed. Run the script again with --yes."
        printf 'Remove them? [y/N] ' >/dev/tty
        answer=""
        read -r answer </dev/tty || answer=""
        case "$answer" in
            y | Y | yes | Yes | YES) ;;
            *) fail "Nothing was removed." ;;
        esac
    fi
    if [ "$(id -u)" = 0 ]; then
        as_root=""
    else
        as_root=sudo
    fi
    keeper=$(hold_root "$as_root" "$$" "remove the packages" removed) || exit 1
    work=$(mktemp -d)
    trap 'rm -rf "$work"; [ -z "$keeper" ] || kill "$keeper" 2>/dev/null || true' EXIT
    # shellcheck disable=SC2086
    set -- $found
    steps=$#
    step=0
    for component in $found; do
        step=$((step + 1))
        echo "[$step/$steps] Removing neutrino-$component"
        remove_package "$kind" "$component" \
            || fail "neutrino-$component could not be removed; the packages after it were left."
        echo "Removed neutrino-$component"
    done
}

# ---- install ---------------------------------------------------------------

main() {
    component=""
    is_uninstall=""
    is_yes=""
    for argument in "$@"; do
        case "$argument" in
            --uninstall) is_uninstall=1 ;;
            --yes) is_yes=1 ;;
            *)
                [ -z "$component" ] || fail "Name one of hub, agent or client, not $component and $argument."
                component=$argument
                ;;
        esac
    done
    if [ -n "$is_uninstall" ]; then
        uninstall "$component" "$is_yes"
        return
    fi
    [ -z "$is_yes" ] || fail "--yes is an option of --uninstall."
    component=${component:-hub}
    case "$component" in
        hub | agent | client) ;;
        *) fail "Name hub, agent or client to install, not $component." ;;
    esac
    if [ "$component" = client ]; then
        RELEASE_SITES=$CLIENT_RELEASE_SITES
    fi

    system=$(uname -s)
    machine=$(machine_name "$(uname -m)") \
        || fail "No Neutrino package is published for $(uname -m)."
    case "$system" in
        Darwin) kind=macos ;;
        Linux)
            kind=$(linux_family "$OS_RELEASE") \
                || fail "No Neutrino package is published for this Linux distribution."
            ;;
        *) fail "No Neutrino package is published for $system." ;;
    esac
    pattern=$(asset_pattern "$component" "$kind" "$machine") \
        || fail "No Neutrino $component package is published for $kind on $machine."
    if [ -z "${NEUTRINO_ASSET_DIR:-}" ] && [ -z "$RELEASE_SITES" ]; then
        fail "This script names no release site; take it from a release, or set NEUTRINO_ASSET_DIR."
    fi

    if [ "$(id -u)" = 0 ]; then
        as_root=""
    else
        as_root=sudo
    fi

    keeper=$(hold_root "$as_root" "$$" "install the package" installed) || exit 1
    work=$(mktemp -d)
    download_pid=""
    trap 'stop_download; rm -rf "$work"; [ -z "$keeper" ] || kill "$keeper" 2>/dev/null || true' EXIT
    trap 'exit 130' INT TERM
    if [ -n "${NEUTRINO_ASSET_DIR:-}" ]; then
        steps=3
        step=1
        source_dir=$NEUTRINO_ASSET_DIR
        [ -f "$source_dir/SHA256SUMS" ] || fail "There is no SHA256SUMS in $source_dir."
    else
        tag=""
        find_github_site
        steps=6
        [ -z "$github_site" ] || steps=7
        step=0
        if [ -n "$github_site" ]; then
            step=$((step + 1))
            read_hosts
            if [ -n "$page_resolve$api_resolve$hosts_file_address" ]; then
                result_line "[$step/$steps] Reading GitHub's addresses" \
                    "$(host_of "$HOSTS_URL") ($(seconds_text "$hosts_took"))"
            else
                result_line "[$step/$steps] Reading GitHub's addresses" "not reached, DNS is used"
            fi
        fi
        step=$((step + 1))
        mkdir "$work/latest"
        tag=${NEUTRINO_VERSION:-}
        if [ -n "$tag" ]; then
            [ -z "$github_site" ] || read_listing "tags/$tag"
            result_line "[$step/$steps] Finding the latest release" "$tag (given)"
        else
            latest_tag
            result_line "[$step/$steps] Finding the latest release" \
                "$tag ($(way_text "$tag_way"), $(seconds_text "$tag_took"))"
        fi
        step=$((step + 1))
        fetch_sums
        result_line "[$step/$steps] Reading SHA256SUMS" "$(site_name "$sums_site")"
        source_dir=$work
    fi

    found=$(find_asset "$source_dir/SHA256SUMS" "$pattern")
    [ -n "$found" ] \
        || fail "The release publishes no Neutrino $component package for $kind on $machine."
    expected=${found%% *}
    name=${found#* }
    if [ -z "${NEUTRINO_ASSET_DIR:-}" ]; then
        step=$((step + 1))
        echo "[$step/$steps] Testing the download sites ($TEST_S s)"
        test_sites "$name"
        show_test
        first_site=$(head -n 1 "$work/order")
        [ -n "$first_site" ] \
            || fail "No release site served $name: $(awk '$2 == "failed" { print $1, $6 }' "$work/test/result" \
                | while read -r failed_site failed_reason; do
                    echo "$(host_of "$(site_field "$failed_site" files)") ($failed_reason)"
                done | paste -s -d ',' | sed 's/,/, /g')."
        using=""
        best=$(awk -v i="$first_site" '$1 == i { print $4 }' "$work/test/result")
        [ "$best" -ge "$PARALLEL_BELOW" ] || using=", $CONNECTIONS connections"
        [ "$best" = 0 ] || using="$using (fastest connection $(speed_text "$best"))"
        echo "      Using $(site_name "$first_site")$using"
        step=$((step + 1))
        fetch_package "$name" "$expected" "$step"
    fi
    package="$source_dir/$name"
    [ -f "$package" ] || fail "There is no $name in $source_dir."
    [ -z "${NEUTRINO_ASSET_DIR:-}" ] \
        || result_line "[1/$steps] Finding the package in $source_dir" "$name"
    [ "$(sha256_of "$package")" = "$expected" ] \
        || fail "$name does not match its SHA256SUMS line; nothing was installed."
    step=$((step + 1))
    result_line "[$step/$steps] Checking the file's SHA256" ok
    case "$package" in
        /*) ;;
        *) package="$(pwd)/$package" ;;
    esac

    [ "$kind" = macos ] || wait_for_cloud_init
    [ "$kind" != rpm ] || enable_epel "$OS_RELEASE"
    step=$((step + 1))
    echo "[$step/$steps] Installing $name"
    case "$kind" in
        macos) $as_root installer -pkg "$package" -target / ;;
        deb) install_deb "$package" ;;
        rpm) run_dnf install -y "$package" ;;
        arch) install_arch "$package" ;;
    esac
    echo "Installed $name"

    case "$component" in
        agent)
            if [ "$kind" = macos ]; then
                binding=$AGENT_BINDING_MACOS
            else
                binding=$AGENT_BINDING_LINUX
            fi
            if $as_root ${as_root:+-n} grep -Eq '"token"[[:space:]]*:[[:space:]]*"[^"]' "$binding" 2>/dev/null \
                && $as_root ${as_root:+-n} grep -Eq '"hub_key"[[:space:]]*:[[:space:]]*"[^"]' "$binding" 2>/dev/null; then
                return 0
            fi
            echo "Next, join this machine to a hub: ${as_root:+$as_root }nagent join '<enrollment link from the hub's Agents page>'"
            return 0
            ;;
        client)
            is_client_bound "$kind" && return 0
            echo "Next, join this computer to a hub: nclient hub join '<client link from the hub's Clients page>'"
            return 0
            ;;
    esac
    if [ "$kind" = macos ]; then
        nhub=$HUB_COMMAND_MACOS
        settings=$HUB_SETTINGS_MACOS
    else
        nhub=$HUB_COMMAND_LINUX
        settings=$HUB_SETTINGS_LINUX
    fi
    if hub_is_set_up "$settings"; then
        address=$($as_root ${as_root:+-n} "$nhub" open --print 2>/dev/null) || address=""
        if [ -n "$address" ]; then
            echo "The hub was upgraded; its panel is at: $address"
        else
            echo "The hub was upgraded; ${as_root:+$as_root }nhub open opens its panel."
        fi
        return 0
    fi
    if (: </dev/tty) 2>/dev/null; then
        $as_root "$nhub" setup </dev/tty
        return
    fi
    address=$($as_root ${as_root:+-n} "$nhub" open --print 2>/dev/null) || address=""
    if [ -n "$address" ]; then
        echo "Next, set the hub up in a browser at: $address"
    else
        echo "Next, set the hub up: ${as_root:+$as_root }nhub open"
    fi
}

main "$@"
