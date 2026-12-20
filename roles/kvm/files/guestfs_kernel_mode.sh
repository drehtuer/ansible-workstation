#!/bin/bash
# Kernel postinst hook, installed by the kvm role as
# /etc/kernel/postinst.d/zz_kvm_guestfs.
#
# Ubuntu installs /boot/vmlinuz-* with mode 0600.  libguestfs copies that
# kernel into the appliance it boots, so an account that is not root cannot
# use guestfs-tools until the file is readable.  It is made readable by the
# kvm group only, which the account that uses KVM is in already.  WSL never
# boots this kernel -- it runs its own -- so even that exposes nothing of
# the running system.
#
# The kernel packages call every hook with the version as $1 and the image
# path as $2.
set -euo pipefail

image="${2:-/boot/vmlinuz-${1:?kernel version missing}}"
if [[ -f "$image" ]] && getent group kvm >/dev/null; then
    chgrp kvm "$image"
    chmod 0640 "$image"
fi
