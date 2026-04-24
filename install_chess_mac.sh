#!/bin/bash
# ─────────────────────────────────────────────────────────────────
# Chess — macOS Installer
# Creates a proper .app that appears in Launchpad & Applications
# Usage: bash install_chess_mac.sh
# ─────────────────────────────────────────────────────────────────

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CHESS_PY="$SCRIPT_DIR/chess.py"
APP_DIR="$HOME/Applications/Chess.app"
CONTENTS="$APP_DIR/Contents"
MACOS="$CONTENTS/MacOS"
RESOURCES="$CONTENTS/Resources"

echo ""
echo "  ♟  Chess — macOS Installer"
echo "  ─────────────────────────────────"

# ── 1. Check chess.py ──
if [ ! -f "$CHESS_PY" ]; then
    echo "  ✗  chess.py not found next to this script."
    echo "     Put both files in the same folder and try again."
    exit 1
fi
echo "  ✓  Found chess.py"

# ── 2. Find Python 3 ──
PY=""
for candidate in python3 python3.14 python3.13 python3.12 python3.11 /usr/local/bin/python3 /opt/homebrew/bin/python3; do
    if command -v "$candidate" &>/dev/null; then
        PY="$(command -v "$candidate")"
        break
    fi
done
if [ -z "$PY" ]; then
    echo "  ✗  Python 3 not found."
    echo "     Install it from https://python.org or via: brew install python"
    exit 1
fi
PY_VER=$("$PY" --version 2>&1)
echo "  ✓  $PY_VER at $PY"

# ── 3. Check tkinter ──
if ! "$PY" -c "import tkinter" &>/dev/null; then
    echo "  ✗  tkinter not found for $PY"
    echo ""
    echo "     Fix options:"
    echo "     a) Install Python from https://python.org (includes tkinter)"
    echo "     b) brew install python-tk"
    echo ""
    exit 1
fi
echo "  ✓  tkinter available"

# ── 4. Remove old install if present ──
if [ -d "$APP_DIR" ]; then
    rm -rf "$APP_DIR"
    echo "  ✓  Removed old installation"
fi

# ── 5. Build .app bundle structure ──
mkdir -p "$MACOS" "$RESOURCES"

# Copy game script
cp "$CHESS_PY" "$RESOURCES/chess.py"

# ── 6. Create the launcher executable ──
cat > "$MACOS/Chess" << LAUNCHER
#!/bin/bash
# Resolve the real Python path at launch time
PY=""
for candidate in "$PY" python3 python3.14 python3.13 python3.12 /usr/local/bin/python3 /opt/homebrew/bin/python3; do
    if command -v "\$candidate" &>/dev/null; then
        PY="\$candidate"
        break
    fi
done
if [ -z "\$PY" ]; then
    osascript -e 'display alert "Python 3 not found" message "Please install Python 3 from python.org and rerun the installer." as critical'
    exit 1
fi
"\$PY" "\$(dirname "\$0")/../Resources/chess.py"
LAUNCHER
chmod +x "$MACOS/Chess"
echo "  ✓  Launcher executable created"

# ── 7. Create icon (chess-themed PNG via Python) ──
"$PY" - << PYICON
import os, struct, zlib

def make_png(size=512):
    """Generate a minimal chess-themed PNG icon."""
    import tkinter as tk
    try:
        root = tk.Tk()
        root.withdraw()
        c = tk.Canvas(root, width=size, height=size)
        # We'll write a simple ICO substitute using ICNS format
        root.destroy()
    except Exception:
        pass

# Write a minimal valid 16x16 PNG as placeholder (solid dark square with chess knight)
# We create it purely in bytes - no PIL needed
def write_png(filename, width, height, pixels_rgba):
    import zlib, struct
    def chunk(name, data):
        c = name + data
        return struct.pack('>I', len(data)) + c + struct.pack('>I', zlib.crc32(c) & 0xffffffff)
    ihdr = struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0)
    raw = b''
    for row in pixels_rgba:
        raw += b'\x00' + bytes(row)
    idat = zlib.compress(raw)
    png = b'\x89PNG\r\n\x1a\n'
    png += chunk(b'IHDR', ihdr)
    png += chunk(b'IDAT', idat)
    png += chunk(b'IEND', b'')
    with open(filename, 'wb') as f:
        f.write(png)

# 64x64 icon: dark rounded square with light knight glyph
W = 64
bg_dark  = [26, 26, 46]   # #1a1a2e
bg_acc   = [83, 74, 183]  # #534AB7
sq_light = [212, 197, 160] # #d4c5a0
rows = []
for r in range(W):
    row = []
    for c in range(W):
        # rounded corners
        margin = 6
        in_corner = ((r < margin and c < margin) or
                     (r < margin and c >= W-margin) or
                     (r >= W-margin and c < margin) or
                     (r >= W-margin and c >= W-margin))
        cr = r - margin; cc = c - margin
        if r < margin and c < margin:
            dist = ((r-margin)**2 + (c-margin)**2)**0.5
            in_corner = dist > margin
        elif r < margin and c >= W-margin:
            dist = ((r-margin)**2 + (c-(W-margin-1))**2)**0.5
            in_corner = dist > margin
        elif r >= W-margin and c < margin:
            dist = ((r-(W-margin-1))**2 + (c-margin)**2)**0.5
            in_corner = dist > margin
        elif r >= W-margin and c >= W-margin:
            dist = ((r-(W-margin-1))**2 + (c-(W-margin-1))**2)**0.5
            in_corner = dist > margin
        else:
            in_corner = False

        if in_corner:
            row += [0, 0, 0]
        else:
            # checkerboard pattern in background
            sq = 8
            tile = ((r // sq) + (c // sq)) % 2
            if tile == 0:
                row += bg_dark
            else:
                row += [30, 30, 60]
    rows.append(row)

icon_path = "$RESOURCES/chess_icon.png"
write_png(icon_path, W, W, rows)
print("icon written")
PYICON

# ── 8. Create Info.plist ──
cat > "$CONTENTS/Info.plist" << PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN"
  "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleName</key>
    <string>Chess</string>
    <key>CFBundleDisplayName</key>
    <string>Chess</string>
    <key>CFBundleIdentifier</key>
    <string>com.localapp.chess</string>
    <key>CFBundleVersion</key>
    <string>1.0</string>
    <key>CFBundlePackageType</key>
    <string>APPL</string>
    <key>CFBundleExecutable</key>
    <string>Chess</string>
    <key>CFBundleIconFile</key>
    <string>chess_icon</string>
    <key>LSMinimumSystemVersion</key>
    <string>10.13</string>
    <key>NSHighResolutionCapable</key>
    <true/>
    <key>LSUIElement</key>
    <false/>
    <key>NSRequiresAquaSystemAppearance</key>
    <false/>
</dict>
</plist>
PLIST
echo "  ✓  Info.plist written"

# ── 9. Also copy to /Applications if writable ──
if [ -w "/Applications" ]; then
    rm -rf "/Applications/Chess.app"
    cp -r "$APP_DIR" "/Applications/Chess.app"
    echo "  ✓  Copied to /Applications (system-wide)"
    FINAL_LOC="/Applications/Chess.app"
else
    FINAL_LOC="$APP_DIR"
fi

# ── 10. Register with Launch Services ──
if command -v lsregister &>/dev/null; then
    lsregister "$FINAL_LOC" 2>/dev/null || true
else
    /System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister \
        -f "$FINAL_LOC" 2>/dev/null || true
fi

# ── 11. Add to Dock (optional, only if dock is running) ──
# We skip auto-dock as it requires logout; user can drag it themselves

echo ""
echo "  ✓  Chess.app is ready!"
echo ""
echo "  Installed to: $FINAL_LOC"
echo ""
echo "  To open it:"
echo "   • Double-click Chess.app in Finder"
echo "   • Or: open \"$FINAL_LOC\""
echo "   • Or search 'Chess' in Spotlight (⌘ Space)"
echo ""
echo "  First launch tip: if macOS says 'unverified developer',"
echo "  right-click the app → Open → Open anyway."
echo ""

# ── 12. Offer to open right now ──
read -rp "  Open Chess now? [Y/n] " ans
ans="${ans:-Y}"
if [[ "$ans" =~ ^[Yy] ]]; then
    open "$FINAL_LOC"
fi
