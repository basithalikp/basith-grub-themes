#!/usr/bin/env bash
set -euo pipefail

THEME_BASE="/boot/grub/themes"
STATE_DIR="/var/lib/grub-theme-cycler"
STATE_FILE="$STATE_DIR/current_index"
GRUB_DEFAULT="/etc/default/grub"

THEMES=(
    "01-sovereign-chassis"
    "02-monadic-materiality"
    "03-hypervisors-crucible"
    "04-monarch-containment"
    "05-nocturnal-familiar"
    "06-brutalist-tungsten"
)

mkdir -p "$STATE_DIR"

# Read previous index or default to -1 so first run selects index 0
if [[ -f "$STATE_FILE" ]] && [[ "$(cat "$STATE_FILE")" =~ ^[0-9]+$ ]]; then
    LAST_INDEX=$(cat "$STATE_FILE")
else
    LAST_INDEX=-1
fi

NEXT_INDEX=$(( (LAST_INDEX + 1) % ${#THEMES[@]} ))
SELECTED_THEME="${THEMES[$NEXT_INDEX]}"
TARGET_THEME_TXT="$THEME_BASE/$SELECTED_THEME/theme.txt"

if [[ ! -f "$TARGET_THEME_TXT" ]]; then
    echo "[ERROR] Theme manifest absent: $TARGET_THEME_TXT" >&2
    exit 1
fi

# Mutate /etc/default/grub idempotently
if grep -qE '^#?GRUB_THEME=' "$GRUB_DEFAULT"; then
    sed -i -E "s|^#?GRUB_THEME=.*|GRUB_THEME=\"$TARGET_THEME_TXT\"|" "$GRUB_DEFAULT"
else
    echo "GRUB_THEME=\"$TARGET_THEME_TXT\"" >> "$GRUB_DEFAULT"
fi

# Ensure graphical terminal output is enforced
if grep -qE '^#?GRUB_TERMINAL_OUTPUT=' "$GRUB_DEFAULT"; then
    sed -i -E 's|^#?GRUB_TERMINAL_OUTPUT=.*|GRUB_TERMINAL_OUTPUT="gfxterm"|' "$GRUB_DEFAULT"
else
    echo 'GRUB_TERMINAL_OUTPUT="gfxterm"' >> "$GRUB_DEFAULT"
fi

# Commit new configuration for the subsequent boot cycle
grub-mkconfig -o /boot/grub/grub.cfg

# Persist state only after grub-mkconfig succeeds
echo "$NEXT_INDEX" > "$STATE_FILE"
logger -t grub-theme-cycler "Queued GRUB theme [$SELECTED_THEME] for next boot."
