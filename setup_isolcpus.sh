#!/bin/bash
#
# setup_isolcpus.sh — Add/verify the isolcpus=3 kernel parameter on Raspberry Pi
#
# Consolidates: add_isolcpus_to_cmdline.sh  run_isolcpus_fix.sh
#               manual_cmdline_fix.sh        fix_cmdline_properly.sh
#               fix_cmdline_syntax.sh        direct_cmdline_fix.sh
#
# What it does:
#   isolcpus=3 isolates CPU core 3 from the kernel scheduler, dedicating it
#   for use by the LED matrix display process. This improves frame-rate
#   consistency and reduces flickering during animations.
#
# Usage:
#   ./setup_isolcpus.sh                  # Run locally on the Pi (auto-fix)
#   ./setup_isolcpus.sh --remote [HOST]  # Run via SSH (default: pi@192.168.0.118)
#   ./setup_isolcpus.sh --check          # Check-only — print status, no changes
#   ./setup_isolcpus.sh --fix-typo       # Fix "isolcpus=3ial0" syntax error only
#   ./setup_isolcpus.sh --force          # Non-interactive (skip confirm prompts)
#   ./setup_isolcpus.sh --help           # Show this help text

set -euo pipefail

# Save original args for re-exec via sudo (needs_root)
ORIGINAL_ARGS=("$@")

# ──── Configuration ────
REMOTE_USER="pi"
REMOTE_HOST="192.168.0.118"
REMOTE="${REMOTE_USER}@${REMOTE_HOST}"
MODE="auto"
FORCE=false

# ──── Colors ────
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
CYAN='\033[0;36m'
NC='\033[0m'

info()  { echo -e "${GREEN}[INFO]${NC}  $*"; }
warn()  { echo -e "${YELLOW}[WARN]${NC}  $*"; }
error() { echo -e "${RED}[ERROR]${NC} $*"; }
h()     { echo -e "${CYAN}$*${NC}"; }

# ──── Argument parsing ────
while [[ $# -gt 0 ]]; do
    case "$1" in
        --remote)
            MODE="remote"
            if [[ $# -gt 1 && ! "$2" =~ ^- ]]; then
                REMOTE="$2"
                shift
            fi
            shift
            ;;
        --check)   MODE="check";    shift ;;
        --fix-typo) MODE="fix-typo"; shift ;;
        --force)   FORCE=true;      shift ;;
        --help|-h)
            # Extract usage from header comments, skipping the shebang
            sed -n '/^#![^\[]/!{ /^#/p; /^$/q }' "$0" | sed 's/^# \?//'
            exit 0
            ;;
        *) echo "Unknown option: $1"; exit 1 ;;
    esac
done

# ──── Helpers ────
is_pi() {
    local arch
    arch=$(uname -m)
    [[ "$arch" == "armv7l" || "$arch" == "aarch64" ]]
}

find_cmdline() {
    if [[ -f "/boot/firmware/cmdline.txt" ]]; then
        echo "/boot/firmware/cmdline.txt"
    elif [[ -f "/boot/cmdline.txt" ]]; then
        echo "/boot/cmdline.txt"
    else
        echo ""
    fi
}

needs_root() {
    if [[ $EUID -ne 0 ]]; then
        error "This operation requires root privileges."
        info "Re-running with sudo..."
        exec sudo "$0" "${ORIGINAL_ARGS[@]}"
    fi
}

# ──── Operations (run on Pi) ────

do_check() {
    local path
    path=$(find_cmdline)

    if [[ -z "$path" ]]; then
        error "cmdline.txt not found. Is this a Raspberry Pi?"
        return 1
    fi

    local content
    content=$(cat "$path")
    echo ""
    h "================================================"
    h "  isolcpus Status Check"
    h "================================================"
    echo ""
    echo "  File: $path"
    echo ""
    echo "  Content: $content"
    echo ""

    if echo "$content" | grep -q 'isolcpus=3ial0'; then
        warn "SYNTAX ERROR: 'isolcpus=3ial0' should be 'isolcpus=3 serial0'"
        echo "  Run with --fix-typo to correct."
    fi

    if echo "$content" | grep -q 'isolcpus='; then
        local isoline
        isoline=$(echo "$content" | grep -o 'isolcpus=[^ ]*')
        echo -e "  Status: ${GREEN}Present ($isoline)${NC}"
    else
        echo -e "  Status: ${YELLOW}Not present${NC}"
    fi
    h "================================================"
    echo ""
}

do_fix_typo() {
    local path
    path=$(find_cmdline)

    [[ -z "$path" ]] && { error "cmdline.txt not found."; return 1; }

    if ! grep -q 'isolcpus=3ial0' "$path"; then
        info "No 'isolcpus=3ial0' typo found. Nothing to fix."
        return 0
    fi

    warn "Found malformed 'isolcpus=3ial0' in $path"

    if ! $FORCE; then
        echo ""
        read -p "Fix 'isolcpus=3ial0' -> 'isolcpus=3 serial0'? (y/N): " -n 1 -r
        echo ""
        [[ ! $REPLY =~ ^[Yy]$ ]] && { info "Skipped."; return 0; }
    fi

    needs_root

    cp "$path" "$path.backup.$(date +%Y%m%d_%H%M%S)"
    info "Backup: $path.backup.$(date +%Y%m%d_%H%M%S)"

    if sed -i 's/isolcpus=3ial0/isolcpus=3 serial0/' "$path"; then
        if grep -q 'isolcpus=3 serial0' "$path"; then
            info "Typo fixed successfully!"
        else
            error "sed claimed success but content is wrong. Trying manual edit..."
            local content
            content=$(cat "$path")
            echo "$content" | sed 's/isolcpus=3ial0/isolcpus=3 serial0/' | tee "$path" > /dev/null
            info "Fixed via manual edit."
        fi
    else
        error "sed failed. Trying manual edit..."
        local content
        content=$(cat "$path")
        echo "$content" | sed 's/isolcpus=3ial0/isolcpus=3 serial0/' | tee "$path" > /dev/null
        info "Fixed via manual edit."
    fi

    echo ""
    info "Verification: $(grep 'isolcpus' "$path")"
}

do_setup() {
    local path
    path=$(find_cmdline)

    [[ -z "$path" ]] && { error "cmdline.txt not found. Is this a Raspberry Pi?"; return 1; }

    echo ""
    h "================================================"
    h "  isolcpus Setup"
    h "================================================"
    info "Target: $path"
    echo ""

    # Fix any existing typos first
    do_fix_typo

    local content
    content=$(cat "$path")
    info "Current content: $content"
    echo ""

    if echo "$content" | grep -q 'isolcpus='; then
        local current_val
        current_val=$(echo "$content" | grep -o 'isolcpus=[0-9]*' | head -1)
        warn "isolcpus already present: $current_val"

        [[ "$current_val" == "isolcpus=3" ]] && { info "isolcpus=3 already set correctly."; return 0; }

        if ! $FORCE; then
            echo ""
            read -p "Update from $current_val to isolcpus=3? (y/N): " -n 1 -r
            echo ""
            [[ ! $REPLY =~ ^[Yy]$ ]] && { info "Skipped."; return 0; }
        fi

        needs_root

        cp "$path" "$path.backup.$(date +%Y%m%d_%H%M%S)"
        info "Backup: $path.backup.$(date +%Y%m%d_%H%M%S)"

        content=$(sed 's/isolcpus=[0-9]*/isolcpus=3/' "$path")
        echo "$content" > "$path"
        info "Updated to isolcpus=3"
    else
        if ! $FORCE; then
            echo ""
            echo "Expected benefits:"
            echo "  - More consistent display frame rates"
            echo "  - Reduced CPU interrupt latency"
            echo "  - Better LED matrix performance"
            echo ""
            echo "Note: CPU core 3 will be isolated from general tasks."
            echo ""
            read -p "Add isolcpus=3 to cmdline.txt? (y/N): " -n 1 -r
            echo ""
            [[ ! $REPLY =~ ^[Yy]$ ]] && { info "Skipped."; return 0; }
        fi

        needs_root

        cp "$path" "$path.backup.$(date +%Y%m%d_%H%M%S)"
        info "Backup: $path.backup.$(date +%Y%m%d_%H%M%S)"

        if echo "$content" | grep -q "quiet"; then
            content=$(echo "$content" | sed 's/quiet/isolcpus=3 quiet/')
        else
            content="$content isolcpus=3"
        fi
        echo "$content" > "$path"
        info "isolcpus=3 added successfully!"
    fi

    echo ""
    info "Updated: $(cat "$path")"
    echo ""

    if ! $FORCE; then
        echo ""
        read -p "Reboot now? (y/N): " -n 1 -r
        echo ""
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            info "Rebooting..."
            reboot
        else
            info "Remember to reboot later: sudo reboot"
        fi
    fi
}

run_on_pi() {
    info "Targeting Pi at $REMOTE..."
    info "Copying script..."
    scp "$0" "$REMOTE:/tmp/setup_isolcpus.sh"
    info "Executing on Pi..."
    ssh "$REMOTE" "chmod +x /tmp/setup_isolcpus.sh && sudo /tmp/setup_isolcpus.sh $ARGS"
}

# ──── Main dispatch ────
ARGS=""
[[ "$MODE" == "check" ]] && ARGS="--check"
[[ "$MODE" == "fix-typo" ]] && ARGS="--fix-typo"
if [[ "$FORCE" == true ]]; then
    ARGS="$ARGS --force"
fi

case "$MODE" in
    remote)
        run_on_pi
        ;;
    check)
        if is_pi; then
            do_check
        else
            ARGS="--check"
            run_on_pi
        fi
        ;;
    fix-typo)
        if is_pi; then
            needs_root
            do_fix_typo
        else
            ARGS="--fix-typo --force"
            run_on_pi
        fi
        ;;
    auto)
        if is_pi; then
            needs_root
            do_setup
        else
            echo ""
            warn "Not running on a Raspberry Pi."
            echo ""
            echo "Options:"
            echo "  $0 --remote             Run on Pi via SSH"
            echo "  $0 --remote --check     Check status on Pi"
            echo "  $0 --remote --fix-typo  Fix typo on Pi"
            echo "  Copy to Pi and run it there directly"
            echo ""
        fi
        ;;
esac
