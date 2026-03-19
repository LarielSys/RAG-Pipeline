"""
Test different screen capture methods to find the most reliable one
Compares: PIL.ImageGrab, dxcam (DXGI), and mss
"""

import time
import sys
from PIL import Image, ImageGrab
import numpy as np

print("=" * 60)
print("SCREEN CAPTURE METHOD COMPARISON")
print("=" * 60)
print()

# Test 1: PIL ImageGrab (current method)
print("1. Testing PIL.ImageGrab (current method)...")
try:
    start = time.time()
    img_pil = ImageGrab.grab()
    elapsed = time.time() - start
    print(f"   ✓ Success: {img_pil.size[0]}x{img_pil.size[1]} in {elapsed*1000:.1f}ms")
    print(f"   Note: Only captures visible windows")
except Exception as e:
    print(f"   ✗ Failed: {e}")
print()

# Test 2: dxcam (DXGI Desktop Duplication API)
print("2. Testing dxcam (DXGI - like AnyDesk uses)...")
try:
    import dxcam
    start = time.time()
    camera = dxcam.create()
    elapsed_init = time.time() - start
    
    start = time.time()
    frame = camera.grab()
    elapsed_grab = time.time() - start
    
    if frame is not None:
        img_dxcam = Image.fromarray(frame)
        print(f"   ✓ Success: {img_dxcam.size[0]}x{img_dxcam.size[1]}")
        print(f"   Init: {elapsed_init*1000:.1f}ms, Grab: {elapsed_grab*1000:.1f}ms")
        print(f"   Advantage: Can capture windows even when obscured!")
        camera.release()
    else:
        print(f"   ✗ Failed: grab() returned None")
except Exception as e:
    print(f"   ✗ Failed: {e}")
print()

# Test 3: python-mss
print("3. Testing mss (cross-platform)...")
try:
    import mss
    start = time.time()
    with mss.mss() as sct:
        monitor = sct.monitors[1]  # Primary monitor
        screenshot = sct.grab(monitor)
        elapsed = time.time() - start
        img_mss = Image.frombytes('RGB', screenshot.size, screenshot.bgra, 'raw', 'BGRX')
        print(f"   ✓ Success: {img_mss.size[0]}x{img_mss.size[1]} in {elapsed*1000:.1f}ms")
        print(f"   Note: Fast but may have same visibility issues as PIL")
except Exception as e:
    print(f"   ✗ Failed: {e}")
print()

print("=" * 60)
print("RECOMMENDATION:")
print("=" * 60)
print("Use dxcam (DXGI) for:")
print("  • Capturing windows even when obscured/hidden")
print("  • More reliable screen capture like AnyDesk")
print("  • Better performance on Windows")
print()
print("Keep PIL ImageGrab as fallback if dxcam fails")
print("=" * 60)
