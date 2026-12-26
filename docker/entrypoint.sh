#!/bin/sh
# Start the framework as the owner of the folder of experiments, so that the results belong to the user of the host when
#  this folder is mounted from it. If the owner is root, which is also the user of the host with rootless Docker or
#  Podman, nothing has to be changed.
set -e

uid=$(stat -c %u "$HOME/Experiments")
gid=$(stat -c %g "$HOME/Experiments")

if [ "$(id -u)" -eq 0 ] && [ "$uid" -ne 0 ]; then
    if [ "$uid:$gid" != "$(id -u user):$(id -g user)" ]; then
        groupmod -o -g "$gid" user
        usermod -o -u "$uid" user  # this also changes the owner of the home folder
    fi
    set -- setpriv --reuid "$uid" --regid "$gid" --init-groups python3 /opt/rpl-attacks/main.py "$@"
else
    set -- python3 /opt/rpl-attacks/main.py "$@"
fi
exec "$@"
