#!/bin/sh
# The linker of the static musl build of cc-switch-headless. It drops each GUI
# library from the link line, then links with cc. When that link fails, it
# writes a function that aborts for each undefined GUI function the linker
# names, and links again with them. An undefined name of anything else fails
# the link. CC_SWITCH_LINK_DIR names a directory it writes into.
set -u
dir="${CC_SWITCH_LINK_DIR:?CC_SWITCH_LINK_DIR names no directory}"
mkdir -p "$dir"
# The GUI libraries, as -l names, and the GUI functions, as name prefixes.
gui_libraries='^-l(gtk-|gdk-|gdk_pixbuf-|atk-|cairo|pango|gio-|glib-|gobject-|gmodule-|soup-|webkit2gtk-|javascriptcoregtk-|xdo$|wayland-|harfbuzz|rsvg-|ayatana-|appindicator)'
gui_functions='^(g_|gtk_|gdk_|webkit_|soup_|jsc_|pango_|atk_|cairo_|wl_|xdo_)'

for arg do
  shift
  if printf '%s\n' "$arg" | grep -Eq "$gui_libraries"; then
    continue
  fi
  case "$arg" in
    @*)
      grep -Ev "$gui_libraries" "${arg#@}" > "$dir/arguments"
      arg="@$dir/arguments"
      ;;
  esac
  set -- "$@" "$arg"
done

if cc "$@" 2> "$dir/first_link.log"; then
  : > "$dir/undefined.txt"
  exit 0
fi
sed -n "s/.*undefined reference to [\`']\([A-Za-z_][A-Za-z0-9_]*\)'.*/\1/p" \
  "$dir/first_link.log" | sort -u > "$dir/undefined.txt"
if [ ! -s "$dir/undefined.txt" ]; then
  cat "$dir/first_link.log" >&2
  exit 1
fi
if grep -Evq "$gui_functions" "$dir/undefined.txt"; then
  echo "undefined names outside the GUI libraries:" >&2
  grep -Ev "$gui_functions" "$dir/undefined.txt" >&2
  exit 1
fi
{
  echo '/* Written by musl_linker.sh: GUI functions cc-switch-headless never calls. */'
  echo '#include <stdlib.h>'
  sed 's/.*/void &(void) { abort(); }/' "$dir/undefined.txt"
} > "$dir/gui_stubs.c"
"${CC_SWITCH_STUB_CC:-musl-gcc}" -c -O2 -fPIC -o "$dir/gui_stubs.o" "$dir/gui_stubs.c" || exit 1
cc "$@" "$dir/gui_stubs.o"
