import sys, time, json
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

def walk(ctrl, depth=0, maxdepth=18, out=None):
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
            out.append(c)
            walk(c, depth + 1, maxdepth, out)
        except Exception:
            pass
    return out

t0 = time.time()
win = find_edge()
if not win:
    print(json.dumps({"error": "edge window not found"}, ensure_ascii=False))
    sys.exit(1)

nodes = walk(win, 0, 16)
res = {"window": win.Name, "count": len(nodes), "elapsed": round(time.time() - t0, 2)}
hits = []
for n in nodes:
    try:
        cn = n.ClassName or ''
        nm = n.Name or ''
    except Exception:
        continue
    if 'video-js' in cn:
        hits.append({"type": "vjs", "class": cn, "rect": [n.BoundingRectangle.left, n.BoundingRectangle.top, n.BoundingRectangle.right, n.BoundingRectangle.bottom]})
    elif 'playTopic-dialog' in (n.AutomationId or ''):
        hits.append({"type": "dialog", "class": cn, "id": n.AutomationId})
res["hits"] = hits

# 弹题内容
topics = []
for n in nodes:
    try:
        cn = n.ClassName or ''
    except Exception:
        continue
    if cn in ('topic-item', 'topic-list') or ('topic' in cn):
        topics.append({"class": cn, "name": (n.Name or '')[:80]})
res["topics"] = topics

# 文本节点（判断反馈：正确答案）
texts = []
for n in nodes:
    try:
        if n.ControlTypeName == 'TextControl':
            t = (n.Name or '').strip()
            if t and ('正确' in t or '答案' in t or '错误' in t or '判断题' in t or '单选题' in t or '多选题' in t):
                texts.append(t[:100])
    except Exception:
        pass
res["texts"] = texts

print(json.dumps(res, ensure_ascii=False))
