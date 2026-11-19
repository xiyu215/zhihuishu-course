import sys, time, json
from collections import Counter
import uiautomation as auto

def find_edge():
    root = auto.GetRootControl()
    for w in root.GetChildren():
        try:
            if w.ClassName == 'Chrome_WidgetWin_1' and 'Edge' in (w.Name or ''):
                return w
        except Exception:
            pass
    return None

def walk(ctrl, depth=0, maxdepth=30, out=None):
    if out is None:
        out = []
    if depth > maxdepth:
        return out
    try:
        children = ctrl.GetChildren()
    except Exception:
        children = []
    for c in children:
        try:
            out.append((depth, c))
            walk(c, depth + 1, maxdepth, out)
        except Exception:
            pass
    return out

t0 = time.time()
win = find_edge()
nodes = walk(win, 0, 30)
res = {"count": len(nodes), "elapsed": round(time.time() - t0, 2)}

cnt = Counter()
interesting = []
for d, n in nodes:
    try:
        cn = n.ClassName or ''
        ct = n.ControlTypeName or ''
        nm = (n.Name or '')[:60]
    except Exception:
        continue
    cnt[cn[:40]] += 1
    low = cn.lower()
    if 'vjs' in low or 'video' in low or 'able-player' in low or 'topic' in low or 'dialog' in low:
        r = n.BoundingRectangle
        interesting.append({"d": d, "ct": ct, "class": cn[:120], "name": nm,
                            "rect": [r.left, r.top, r.right, r.bottom], "aid": (n.AutomationId or '')[:40]})
res["interesting"] = interesting
res["top_classes"] = cnt.most_common(25)
print(json.dumps(res, ensure_ascii=False))
