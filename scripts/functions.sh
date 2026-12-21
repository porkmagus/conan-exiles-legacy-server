#!/bin/bash

# shellcheck disable=SC2034  # used by the scripts that source this file
DATA=/home/steam/server-files
GAME="$DATA/game"
RUNTIME=/usr/local/lib/conan-server
STATE=/tmp/hamcult-legacy
LAUNCHED="$STATE/launched"
READY="$STATE/ready"

# Log output is plain text. Colour is added only on a terminal, and never when NO_COLOR is set
# (https://no-color.org). ACCENT is HamCult's hot pink #E34C86 in the best form the terminal has.
# Every line goes to stdout, so the order in `docker logs` is the order it happened.
ACCENT=
if [ -t 1 ] && [ -z "${NO_COLOR:-}" ] && [ "${TERM:-dumb}" != dumb ]; then
  case "${COLORTERM:-}:${TERM:-}" in
    truecolor:*|24bit:*) ACCENT='38;2;227;76;134' ;;
    *:*256color*) ACCENT='38;5;168' ;;
    *) ACCENT='35' ;;
  esac
fi

# Log TAG MESSAGE: prints "[TAG]   MESSAGE". The message is printed literally.
# OK and READY are green, WARN amber, ERROR red, INFO uncoloured; the phase tags (INIT, UPDATE, MODS,
# BACKUP, START, STOP, RESTART) are in the accent colour.
Log() {
  local label="[$1]" color="1;$ACCENT"
  case "$1" in
    OK)    label="[ OK ]"; color='1;32' ;;
    READY) color='1;32' ;;
    WARN)  color='1;33' ;;
    ERROR) color='1;31' ;;
    INFO)  color= ;;
  esac
  if [ -n "$ACCENT" ] && [ -n "$color" ]; then
    printf '\033[%sm%-8s\033[0m %s\n' "$color" "$label" "$2"
  else
    printf '%-8s %s\n' "$label" "$2"
  fi
}
# "1 mod", "2 mods": the number $1 and the word $2, with an s unless the number is 1.
plural() {
  if [ "$1" = 1 ]; then echo "1 $2"; else echo "$1 ${2}s"; fi
}

# The startup banner: the approved HamCult asset, printed whole and unmodified, then the game, the actual
# runtime and the image's commit.
Banner() {
  local os runtime image
  # The approved asset is the first output, whole and untouched; probing comes after it.
  if [ -n "$ACCENT" ]; then printf '\033[%sm' "$ACCENT"; fi
  cat /branding || Log ERROR "Cannot read /branding"
  if [ -n "$ACCENT" ]; then printf '\033[0m'; fi
  # shellcheck source=/dev/null
  os=$(. /etc/os-release && echo "$PRETTY_NAME")
  runtime=$(wine --version 2>/dev/null || echo "Wine (version unknown)")
  image=$(cut -c1-7 /etc/hamcult-revision 2>/dev/null)
  case "$image" in ""|local) image="local build" ;; *) image="image $image" ;; esac
  if [ -n "$ACCENT" ]; then
    printf '\n\033[1;%sm%s\033[0m\n\033[2m%s\033[0m\n\n' "$ACCENT" "Conan Exiles Legacy Dedicated Server" \
      "$os · $(uname -m) · $runtime · $image"
  else
    printf '\nConan Exiles Legacy Dedicated Server\n%s · %s · %s · %s\n\n' "$os" "$(uname -m)" "$runtime" "$image"
  fi
}

set_ini_value() {
  crudini --set "$1" "$2" "$3" "$4" 2>/dev/null || { Log ERROR "Could not set $3 in $1"; return 1; }
}
