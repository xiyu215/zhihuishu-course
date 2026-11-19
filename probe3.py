# -*- coding: utf-8 -*-
import ctypes, json
import uiautomation as auto
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    pass

def find_edge():
    for w in auto.GetRootControl().GetChildren():
        try:
            if w.ClassName == 'Chrome_WidgetWin_1' and 'Edge' in (w.Name or ''):
                return w
        except Exception:
            pass
    return None

win = find_edge()
out = {}
try:
    tech = win.GroupControl(AutomationId='vjs_container_html5_api', searchDepth=30)
    if tech.Exists(0.2):
        out['tech_name'] = tech.Name
        out['patterns'] = [p for p in ('Value', 'RangeValue', 'Toggle', 'Invoke') if hasattr(tech, 'Get%sPattern' % p)]
        if tech.GetValuePattern and tech.GetValuePattern():
            try:
                out['value'] = tech.GetValuePattern().Value
            except Exception as e:
                out['value_err'] = repr(e)
        try:
            out['help_text'] = tech.HelpText
            out['item_status'] = tech.ItemStatus
            out['full_desc'] = tech.FullDescription
        except Exception as e:
            out['attr_err'] = repr(e)
except Exception as e:
    out['err'] = repr(e)

# 目录里已完成标记：读取 "fl time_icofinish" 元素的父项
marks = []
try:
    for d, c in []:
        pass
except Exception:
    pass
print(json.dumps(out, ensure_ascii=False))
