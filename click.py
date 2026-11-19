# -*- coding: utf-8 -*-
"""点击工具：python click.py X Y [--activate] [--wait 秒]"""
import ctypes
import sys
import time

import uiautomation as auto

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    pass

user32 = ctypes.windll.user32


def click(x, y):
    user32.SetCursorPos(int(x), int(y))
    time.sleep(0.15)
    user32.mouse_event(0x0002, 0, 0, 0, 0)
    time.sleep(0.07)
    user32.mouse_event(0x0004, 0, 0, 0, 0)


def main():
    x = int(sys.argv[1])
    y = int(sys.argv[2])
    if '--activate' in sys.argv:
        for w in auto.GetRootControl().GetChildren():
            try:
                nm = w.Name or ''
                if w.ClassName == 'Chrome_WidgetWin_1' and 'Edge' in nm and 'Microsoft' in nm:
                    if user32.GetForegroundWindow() != w.NativeWindowHandle:
                        w.SetActive()
                        time.sleep(0.6)
                    break
            except Exception:
                continue
    click(x, y)
    time.sleep(float(sys.argv[sys.argv.index('--wait') + 1]) if '--wait' in sys.argv else 1.2)
    print('clicked %d,%d' % (x, y))


if __name__ == '__main__':
    main()
