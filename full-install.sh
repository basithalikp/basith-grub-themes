#!/usr/bin/env bash
set -euo pipefail

if [[ $EUID -ne 0 ]]; then
    exec sudo "$0" "$@"
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
THEME_BASE="/boot/grub/themes"

# 1. Environment verification
for cmd in grub-mkconfig grub-mkfont python3 systemctl; do
    if ! command -v "$cmd" >/dev/null 2>&1; then
        echo "[ERROR] Required command missing: $cmd" >&2
        exit 1
    fi
done

if ! python3 -c "import PIL" >/dev/null 2>&1; then
    echo "[INFO] Installing python-pillow via pacman..."
    pacman -S --noconfirm --needed python-pillow
fi

# 2. Asset synthesis trigger (if any theme is missing background.png or .pf2 fonts)
NEEDS_SYNTH=0
for theme_dir in "$SCRIPT_DIR"/themes/*/; do
    if [[ ! -s "${theme_dir}assets/background.png" ]] || ! compgen -G "${theme_dir}fonts/*.pf2" >/dev/null; then
        NEEDS_SYNTH=1
        break
    fi
done

if [[ $NEEDS_SYNTH -eq 1 ]]; then
    echo "[INFO] Synthesizing procedural theme assets..."
    python3 "$SCRIPT_DIR/tools/synthesize_assets.py"
fi

# 3. Bulk theme provisioning
mkdir -p "$THEME_BASE"
for theme_dir in "$SCRIPT_DIR"/themes/*/; do
    theme_name="$(basename "$theme_dir")"
    target_dir="$THEME_BASE/$theme_name"
    rm -rf "$target_dir"
    mkdir -p "$target_dir"
    cp -r "${theme_dir}theme.txt" "${theme_dir}assets" "${theme_dir}fonts" "$target_dir/"
    find "$target_dir" -type d -exec chmod 0755 {} +
    find "$target_dir" -type f -exec chmod 0644 {} +
    echo "[OK] Provisioned $target_dir"
done

# 4. Daemon & systemd unit registration
install -m 0755 "$SCRIPT_DIR/grub-theme-cycler.sh" /usr/local/bin/grub-theme-cycler.sh
install -m 0644 "$SCRIPT_DIR/grub-theme-cycler.service" /etc/systemd/system/grub-theme-cycler.service
systemctl daemon-reload
systemctl enable grub-theme-cycler.service

# 5. Initial calibration run (reset state so index 0 is armed for next reboot)
rm -f /var/lib/grub-theme-cycler/current_index
/usr/local/bin/grub-theme-cycler.sh

echo ""
echo "=== GRUB Multiverse Themes Rotation Queue ==="
printf "  %-4s %-28s %s\n" "IDX" "THEME" "STATUS"
for i in 0 1 2 3 4 5; do
    themes=("01-sovereign-chassis" "02-monadic-materiality" "03-hypervisors-crucible" "04-monarch-containment" "05-nocturnal-familiar" "06-brutalist-tungsten")
    status="queued"
    [[ $i -eq 0 ]] && status="ARMED FOR NEXT BOOT"
    printf "  %-4s %-28s %s\n" "[$i]" "${themes[$i]}" "$status"
done
