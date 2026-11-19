# -*- coding: utf-8 -*-
import ctypes, time
import uiautomation as auto

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    pass

import importlib.util
import os
spec = importlib.util.spec_from_file_location(
    'course', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'course.py'))
course = importlib.util.module_from_spec(spec)
spec.loader.exec_module(course)

course.keep_awake = lambda: None
win = course.find_edge()
print('win:', win.Name)
st = course.read_state(win)
print('vjs flags:', [f for f in ('vjs-playing','vjs-paused','vjs-ended') if f in st['vjs']])
print('dialog:', st['dialog'])
items = course.list_items(win)
print('items:', len(items), 'current:', course.current_index(items))
for i, it in enumerate(items[:3]):
    r = it.BoundingRectangle
    print(i, it.Name, (r.left, r.top, r.right, r.bottom))
vjs = st.get('vjs_ctrl')
if vjs:
    r = vjs.BoundingRectangle
    print('vjs rect', (r.left, r.top, r.right, r.bottom))
    area = vjs.GroupControl(ClassName='videoArea', searchDepth=3)
    print('area exists', area.Exists(0.1))
    if area.Exists(0.1):
        r2 = area.BoundingRectangle
        print('area rect', (r2.left, r2.top, r2.right, r2.bottom))
print('cursor', ctypes.windll.user32.GetCursorPos.__call__ if False else '')
