#!/bin/sh
# The pkg-config of the static musl build of cc-switch-headless. It finds
# every library it is asked for and names no flags, so the GTK and WebKit
# crates' build scripts pass and none of their libraries is linked.
for arg in "$@"; do
  case "$arg" in
    --modversion) echo "99.0.0"; exit 0 ;;
    --version) echo "0.29.2"; exit 0 ;;
  esac
done
echo
exit 0
