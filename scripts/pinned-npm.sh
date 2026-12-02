#!/bin/sh
set -eu

old_ifs=$IFS
IFS=:
for directory in $PATH; do
  IFS=$old_ifs
  if [ -n "$directory" ] && [ -x "$directory/node" ] && [ -x "$directory/npm" ]; then
    required_node=$("$directory/node" -p "require('./package.json').engines.node")
    required_npm=$("$directory/node" -p "require('./package.json').engines.npm")
    node_version=$("$directory/node" --version)
    npm_version=$(PATH="$directory:$PATH" "$directory/npm" --version)
    if [ "$node_version" = "v$required_node" ] && [ "$npm_version" = "$required_npm" ]; then
      PATH="$directory:$PATH"
      export PATH
      exec "$directory/npm" "$@"
    fi
  fi
  IFS=:
done
IFS=$old_ifs
printf '%s\n' 'Required Node/npm engine pair is unavailable' >&2
exit 1
