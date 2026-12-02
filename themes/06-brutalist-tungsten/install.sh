#!/usr/bin/env bash
set -euo pipefail

if [[ $EUID -ne 0 ]]; then
    exec sudo "$0" "$@"
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
THEME_NAME="$(basename "$SCRIPT_DIR")"
THEME_DIR="/boot/grub/themes/$THEME_NAME"
GRUB_DEFAULT="/etc/default/grub"

rm -rf "$THEME_DIR"
mkdir -p "$THEME_DIR"
cp -r "$SCRIPT_DIR/theme.txt" "$SCRIPT_DIR/assets" "$SCRIPT_DIR/fonts" "$THEME_DIR/"

find "$THEME_DIR" -type d -exec chmod 0755 {} +
find "$THEME_DIR" -type f -exec chmod 0644 {} +

if grep -qE '^#?GRUB_THEME=' "$GRUB_DEFAULT"; then
    sed -i -E "s|^#?GRUB_THEME=.*|GRUB_THEME=\"$THEME_DIR/theme.txt\"|" "$GRUB_DEFAULT"
else
    echo "GRUB_THEME=\"$THEME_DIR/theme.txt\"" >> "$GRUB_DEFAULT"
fi

if grep -qE '^#?GRUB_TERMINAL_OUTPUT=' "$GRUB_DEFAULT"; then
    sed -i -E 's|^#?GRUB_TERMINAL_OUTPUT=.*|GRUB_TERMINAL_OUTPUT="gfxterm"|' "$GRUB_DEFAULT"
else
    echo 'GRUB_TERMINAL_OUTPUT="gfxterm"' >> "$GRUB_DEFAULT"
fi

grub-mkconfig -o /boot/grub/grub.cfg
echo "[OK] Installed and activated GRUB theme: $THEME_NAME"
