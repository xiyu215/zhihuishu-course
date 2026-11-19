import sys, time
import uiautomation as auto

def find_edge():
    for w in auto.GetRootControl().GetChildren():
        try:
            if w.ClassName == 'Chrome_WidgetWin_1' and 'Edge' in (w.Name or ''):
                return w
        except Exception:
            pass
    return None

def get_vjs(win):
    try:
        c = win.GroupControl(AutomationId='vjs_container', searchDepth=30)
        if c.Exists(0.2):
            return c
    except Exception:
        pass
    return None

def get_dialog(win):
    try:
        c = win.GroupControl(AutomationId='playTopic-dialog', searchDepth=30)
        if c.Exists(0.2):
            return c
    except Exception:
        pass
    return None

def current_item(win):
    try:
        for c in win.GetChildren():
            pass
    except Exception:
        pass
    return None

win = find_edge()
if not win:
    print('no edge')
    sys.exit(1)

dur = float(sys.argv[1]) if len(sys.argv) > 1 else 20
t0 = time.time()
while time.time() - t0 < dur:
    vjs = get_vjs(win)
    dlg = get_dialog(win)
    cls = vjs.ClassName if vjs else 'NO_VJS'
    flags = [f for f in ('vjs-playing', 'vjs-paused', 'vjs-ended', 'vjs-has-started', 'vjs-user-inactive') if f in cls]
    dlgname = ''
    if dlg:
        try:
            texts = []
            for n in dlg.GetChildren():
                texts.append((n.ControlTypeName, (n.Name or '')[:40], (n.ClassName or '')[:30]))
            dlgname = str(texts)[:200]
        except Exception as e:
            dlgname = 'err'
    print(json_line := f"{time.strftime('%H:%M:%S')} vjs={flags} dialog={'Y' if dlg else 'N'} {dlgname}")
    time.sleep(3.0)
