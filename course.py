# -*- coding: utf-8 -*-
"""自动播放智慧树课程 v4：弹题自动答题、真实点击切节、验证码时停手留证。"""
import ctypes
import json
import os
import random
import re
import sys
import time
import winsound

import uiautomation as auto

try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass

def app_dir():
    """程序所在目录：源码模式取脚本目录，打包模式取 exe 目录。"""
    if getattr(sys, 'frozen', False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


BASE = app_dir()
LOG = os.path.join(BASE, 'course.log')
SHOT = os.path.join(BASE, 'shots')
IDXFILE = os.path.join(BASE, 'last_idx.txt')
CONF = os.path.join(BASE, 'config.json')

# 换机器时只需要改这里（或运行 app.py 的「标定滚轮位置」）
DEFAULT_CONFIG = {
    'dir_hover': [1700, 800],    # 滚轮悬停点，须落在左侧章节目录内
    'scroll_zone': [400, 950],   # 目录项纵向可视区间，1080p 下标定
    'total_sections': 0,         # 课程总节数，仅用于界面显示；0 表示未知
}

os.makedirs(SHOT, exist_ok=True)

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32
gdi32 = ctypes.windll.gdi32

user32.GetDC.restype = ctypes.c_void_p
user32.GetDC.argtypes = [ctypes.c_void_p]
user32.ReleaseDC.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
gdi32.CreateCompatibleDC.restype = ctypes.c_void_p
gdi32.CreateCompatibleDC.argtypes = [ctypes.c_void_p]
gdi32.CreateCompatibleBitmap.restype = ctypes.c_void_p
gdi32.CreateCompatibleBitmap.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
gdi32.SelectObject.restype = ctypes.c_void_p
gdi32.SelectObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
gdi32.BitBlt.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                         ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_uint32]
gdi32.GetDIBits.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32,
                            ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint32]
gdi32.DeleteObject.argtypes = [ctypes.c_void_p]
gdi32.DeleteDC.argtypes = [ctypes.c_void_p]

ES_CONTINUOUS = 0x80000000
ES_SYSTEM_REQUIRED = 0x00000001
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_WHEEL = 0x0800
SRCCOPY = 0x00CC0020
DIB_RGB_COLORS = 0

DIR_HOVER = (1700, 800)
SCROLL_TOP = 400
SCROLL_BOTTOM = 950


def load_config():
    cfg = {k: (list(v) if isinstance(v, list) else v) for k, v in DEFAULT_CONFIG.items()}
    try:
        with open(CONF, 'r', encoding='utf-8') as f:
            cfg.update(json.load(f))
    except Exception:
        pass
    return cfg


def save_config(cfg):
    try:
        with open(CONF, 'w', encoding='utf-8') as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
        return True
    except Exception:
        return False


def apply_config(cfg):
    global DIR_HOVER, SCROLL_TOP, SCROLL_BOTTOM
    try:
        DIR_HOVER = (int(cfg['dir_hover'][0]), int(cfg['dir_hover'][1]))
    except Exception:
        pass
    try:
        SCROLL_TOP, SCROLL_BOTTOM = int(cfg['scroll_zone'][0]), int(cfg['scroll_zone'][1])
    except Exception:
        pass


if not os.path.exists(CONF):
    save_config(DEFAULT_CONFIG)
apply_config(load_config())


class POINT(ctypes.Structure):
    _fields_ = [('x', ctypes.c_long), ('y', ctypes.c_long)]


def cursor_pos():
    p = POINT()
    user32.GetCursorPos(ctypes.byref(p))
    return (p.x, p.y)


def log(msg):
    line = time.strftime('%H:%M:%S ') + str(msg)
    try:
        print(line, flush=True)
    except Exception:
        pass
    try:
        with open(LOG, 'a', encoding='utf-8') as f:
            f.write(line + '\n')
    except Exception:
        pass


STATE_HOOK = None


def report(state, detail=''):
    """把状态推给界面层；无界面时静默忽略。"""
    if STATE_HOOK is None:
        return
    try:
        STATE_HOOK(state, detail)
    except Exception:
        pass


def keep_awake():
    try:
        kernel32.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED)
    except Exception:
        pass


def click_xy(x, y):
    user32.SetCursorPos(int(round(x)), int(round(y)))
    time.sleep(random.uniform(0.08, 0.18))
    user32.mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
    time.sleep(random.uniform(0.06, 0.13))
    user32.mouse_event(MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)


def click_ctrl(ctrl, jitter=5):
    r = ctrl.BoundingRectangle
    click_xy((r.left + r.right) / 2 + random.uniform(-jitter, jitter),
             (r.top + r.bottom) / 2 + random.uniform(-jitter, jitter))


def find_edge():
    try:
        for w in auto.GetRootControl().GetChildren():
            nm = w.Name or ''
            if w.ClassName == 'Chrome_WidgetWin_1' and 'Edge' in nm and 'Microsoft' in nm:
                return w
    except Exception:
        pass
    return None


def ensure_foreground(win):
    try:
        if user32.GetForegroundWindow() != win.NativeWindowHandle:
            win.SetActive()
            time.sleep(0.4)
            return True
    except Exception:
        pass
    return False


def walk(ctrl, maxdepth=30, depth=0, out=None):
    if out is None:
        out = []
    if depth > maxdepth:
        return out
    try:
        children = ctrl.GetChildren()
    except Exception:
        children = []
    for c in children:
        out.append((depth, c))
        try:
            walk(c, maxdepth, depth + 1, out)
        except Exception:
            pass
    return out


def read_state(win):
    st = {'vjs': '', 'dialog': False, 'modal': False}
    try:
        vjs = win.GroupControl(AutomationId='vjs_container', searchDepth=30)
        if vjs.Exists(0.12):
            st['vjs'] = vjs.ClassName or ''
            st['vjs_ctrl'] = vjs
    except Exception:
        pass
    try:
        dlg = win.GroupControl(AutomationId='playTopic-dialog', searchDepth=30)
        if dlg.Exists(0.12):
            st['dialog'] = True
            st['dlg_ctrl'] = dlg
    except Exception:
        pass
    if not st['dialog']:
        try:
            m = win.GroupControl(ClassName='v-modal', searchDepth=30)
            if m.Exists(0.08):
                st['modal'] = True
        except Exception:
            pass
    return st


def list_items(win):
    items = []
    for d, c in walk(win, 30):
        try:
            if c.ControlTypeName == 'ListItemControl' and 'clearfix video' in (c.ClassName or ''):
                items.append(c)
        except Exception:
            continue
    return items


def current_index(items):
    for i, c in enumerate(items):
        try:
            if 'current_play' in (c.ClassName or ''):
                return i
        except Exception:
            continue
    return None


def save_idx(idx):
    try:
        with open(IDXFILE, 'w', encoding='utf-8') as f:
            f.write(str(idx))
    except Exception:
        pass


def load_idx():
    try:
        with open(IDXFILE, 'r', encoding='utf-8') as f:
            return int(f.read().strip())
    except Exception:
        return None


def detect_challenge(win):
    for d, c in walk(win, 26):
        try:
            if c.ControlTypeName == 'TextControl':
                t = c.Name or ''
                if '安全验证' in t or '请点击' in t or '拖动滑块' in t or '滑动验证' in t:
                    return t[:40]
        except Exception:
            continue
    return None


def dialog_parts(dlg):
    options, texts, next_btn, close_btn, submit_btn = [], [], None, None, None
    for d, c in walk(dlg, 14):
        try:
            cn = c.ClassName or ''
            nm = (c.Name or '').strip()
            ct = c.ControlTypeName or ''
        except Exception:
            continue
        if ct == 'ListItemControl' and cn == 'topic-item':
            options.append(c)
        elif ct == 'TextControl' and nm:
            texts.append(nm)
            if nm in ('提交', '提交答案', '确定'):
                submit_btn = c
        elif ct == 'ButtonControl' and nm in ('提交', '提交答案', '确定'):
            submit_btn = c
        elif ct == 'Button' and 'btn-next' in cn:
            next_btn = c
        elif ct == 'GroupControl' and cn == 'btn':
            close_btn = c
    return options, texts, next_btn, close_btn, submit_btn


def opt_letter(o):
    try:
        return (o.Name or '').strip()[:1].upper()
    except Exception:
        return ''


def opt_selected(o):
    """判断选项是否处于选中状态：优先 UIA 的 IsSelected，再看 ClassName 标记。"""
    try:
        if bool(o.IsSelected):
            return True
    except Exception:
        pass
    try:
        cn = (o.ClassName or '').lower()
    except Exception:
        cn = ''
    return any(k in cn for k in ('selected', 'active', 'checked', 'choosed'))


DIALOG_MEMO = {}


def handle_dialog_page(win, dlg, tries):
    options, texts, next_btn, close_btn, submit_btn = dialog_parts(dlg)
    joined = ' '.join(texts)
    m = re.search(r'正确答案[：:]\s*((?:[A-Ha-h][\s、,，;；和&]*)+)', joined)
    letters = set(re.findall(r'[A-H]', (m.group(1).upper() if m else '')))
    if not options:
        log('弹题无选项，点关闭')
        if close_btn:
            click_ctrl(close_btn)
        return 0

    # 以选项文本做键：题干里出现“正确答案/错误”等回显时键也不会变
    key = '|'.join(((o.Name or '').strip()) for o in options)
    clicked = DIALOG_MEMO.setdefault(key, set())
    is_multi = ('多选题' in joined) or ('不定项' in joined) or ('多选' in joined)
    time.sleep(random.uniform(1.8, 4.5))
    try:
        cls = ' '.join('%s{%s}' % (opt_letter(o), (o.ClassName or '')[:16]) for o in options)
    except Exception:
        cls = ''
    log('弹题[%s] 选项=%d 已点=%s | %s' % ('多选' if is_multi else '单选', len(options),
                                     (''.join(sorted(clicked)) or '-'),
                                     (m.group(0).strip() if m else joined[:70])))
    log('  结构: ' + cls)

    def toggle(o):
        L = opt_letter(o)
        click_ctrl(o)
        if L in clicked:
            clicked.discard(L)
        else:
            clicked.add(L)
        time.sleep(random.uniform(0.4, 0.85))

    def shutdown(reason=''):
        if reason:
            log('  ' + reason)
        DIALOG_MEMO.pop(key, None)
        if close_btn:
            click_ctrl(close_btn)
            log('  已关闭弹题')
            time.sleep(1.0)
        return 0

    if not letters:
        if is_multi:
            if tries >= 3:
                return shutdown('多选题三轮仍无反馈，关掉继续')
            if tries == 0:
                log('  多选题：逐个点选全部选项，等判定')
            else:
                log('  多选题仍无反馈，补齐未点的选项')
            for o in options:
                if opt_letter(o) not in clicked:
                    toggle(o)
            time.sleep(2.6)
            if submit_btn is not None:
                log('  点提交')
                click_ctrl(submit_btn)
                time.sleep(1.4)
            return tries + 1
        if tries >= 4:
            return shutdown('单选题多轮无反馈，关掉继续')
        pick = random.choice(options)
        try:
            log('  先选 ' + (pick.Name or '')[:14])
        except Exception:
            pass
        toggle(pick)
        time.sleep(1.2)
        if submit_btn is not None:
            click_ctrl(submit_btn)
            time.sleep(1.0)
        return tries + 1

    log('  正确答案=%s' % ''.join(sorted(letters)))
    changed = 0
    for o in options:
        L = opt_letter(o)
        want = L in letters
        sel = L in clicked
        if want and not sel:
            log('   选上 ' + L)
            toggle(o)
            changed += 1
        elif is_multi and (not want) and sel:
            log('   取消 ' + L)
            toggle(o)
            changed += 1
    if changed:
        log('  按正确答案调整 %d 项，等待判定' % changed)
        time.sleep(2.2)
    else:
        log('  选项已与正确答案一致')
    try:
        _o2, texts2, _n2, _c2, _s2 = dialog_parts(dlg)
        j2 = ' '.join(texts2)
        for k in ('错误', '正确', '答对', '答错'):
            if k in j2:
                log('  判定回显: ' + j2[:70])
                break
    except Exception:
        pass
    time.sleep(0.4)

    can_next = False
    if next_btn is not None:
        try:
            can_next = next_btn.IsEnabled and 'disabled' not in (next_btn.ClassName or '')
        except Exception:
            can_next = False
    if can_next:
        log('  下一页弹题')
        click_ctrl(next_btn)
        DIALOG_MEMO.pop(key, None)
        time.sleep(1.2)
        return 0
    return shutdown()


def save_shot(tag):
    try:
        class BI(ctypes.Structure):
            _fields_ = [('biSize', ctypes.c_uint32), ('biWidth', ctypes.c_int32),
                        ('biHeight', ctypes.c_int32), ('biPlanes', ctypes.c_uint16),
                        ('biBitCount', ctypes.c_uint16), ('biCompression', ctypes.c_uint32),
                        ('biSizeImage', ctypes.c_uint32), ('biXPelsPerMeter', ctypes.c_int32),
                        ('biYPelsPerMeter', ctypes.c_int32), ('biClrUsed', ctypes.c_uint32),
                        ('biClrImportant', ctypes.c_uint32)]
        class BH(ctypes.Structure):
            _fields_ = [('bfType', ctypes.c_uint16), ('bfSize', ctypes.c_uint32),
                        ('bfReserved', ctypes.c_uint32), ('bfOffBits', ctypes.c_uint32)]
        w = user32.GetSystemMetrics(0)
        h = user32.GetSystemMetrics(1)
        hdc = user32.GetDC(None)
        mem = gdi32.CreateCompatibleDC(hdc)
        hbmp = gdi32.CreateCompatibleBitmap(hdc, w, h)
        gdi32.SelectObject(mem, hbmp)
        gdi32.BitBlt(mem, 0, 0, w, h, hdc, 0, 0, SRCCOPY)
        bi = BI()
        bi.biSize = 40
        bi.biWidth = w
        bi.biHeight = -h
        bi.biPlanes = 1
        bi.biBitCount = 32
        size = w * h * 4
        buf = ctypes.create_string_buffer(size)
        gdi32.GetDIBits(mem, hbmp, 0, h, buf, ctypes.byref(bi), DIB_RGB_COLORS)
        bh = BH()
        bh.bfType = 0x4D42
        bh.bfSize = 54 + size
        bh.bfOffBits = 54
        path = os.path.join(SHOT, 'shot_%s.bmp' % tag)
        with open(path, 'wb') as f:
            f.write(bytes(bh))
            f.write(bytes(bi))
            f.write(buf.raw)
        gdi32.DeleteObject(hbmp)
        gdi32.DeleteDC(mem)
        user32.ReleaseDC(None, hdc)
        log('截图: ' + path)
    except Exception as e:
        log('截图失败 %r' % e)


def scroll_into_view(target):
    try:
        r = target.BoundingRectangle
    except Exception:
        return
    for _ in range(12):
        try:
            cy = (r.top + r.bottom) / 2
        except Exception:
            return
        if SCROLL_TOP <= cy <= SCROLL_BOTTOM:
            return
        user32.SetCursorPos(*DIR_HOVER)
        delta = -720 if cy > SCROLL_BOTTOM else 720
        for _ in range(2):
            user32.mouse_event(MOUSEEVENTF_WHEEL, 0, 0, ctypes.c_long(delta), 0)
            time.sleep(random.uniform(0.10, 0.20))
        time.sleep(random.uniform(0.4, 0.7))
        try:
            r = target.BoundingRectangle
        except Exception:
            return


def goto_video(win, idx):
    items = list_items(win)
    if idx >= len(items) or idx < 0:
        log('目录索引越界 %s/%d' % (idx, len(items)))
        return False
    target = items[idx]
    try:
        log('切换 -> [%d] %s' % (idx, (target.Name or '')[:40]))
    except Exception:
        pass

    scroll_into_view(target)
    try:
        click_ctrl(target)
    except Exception:
        pass
    time.sleep(random.uniform(3.0, 4.2))
    if current_index(list_items(win)) == idx:
        save_idx(idx)
        return True

    time.sleep(1.0)
    try:
        click_ctrl(target)
    except Exception:
        pass
    time.sleep(3.2)
    if current_index(list_items(win)) == idx:
        save_idx(idx)
        return True

    log('点击未生效，用 Invoke 兜底')
    try:
        p = target.GetInvokePattern()
        if p:
            p.Invoke()
    except Exception:
        pass
    time.sleep(2.8)
    ok = current_index(list_items(win)) == idx
    if ok:
        save_idx(idx)
    return ok


def start_play(win, st):
    ctrl = st.get('vjs_ctrl')
    if not ctrl:
        return
    try:
        area = ctrl.GroupControl(ClassName='videoArea', searchDepth=3)
        click_ctrl(area if area.Exists(0.1) else ctrl, jitter=30)
    except Exception as e:
        log('点播放失败 %r' % e)


def stopped(stop_event):
    return stop_event is not None and stop_event.is_set()


def main(stop_event=None):
    log('=== v4 启动 ===')
    report('search', '正在查找 Edge 窗口…')
    win = None
    for _ in range(60):
        if stopped(stop_event):
            log('启动阶段收到停止指令')
            report('stopped', '')
            return
        win = find_edge()
        if win:
            break
        time.sleep(2)
    if not win:
        log('未找到 Edge 窗口，退出')
        report('error', '未找到标题含「智慧树」的 Edge 窗口')
        return
    log('绑定: ' + (win.Name or '')[:60])
    report('bound', (win.Name or '')[:40])

    last_play_click = 0.0
    play_clicks = 0
    last_state = ''
    no_vjs = 0
    last_beat = time.time()
    last_idx_check = 0.0
    quiz_tries = 0
    refreshes = 0
    challenge = False
    last_challenge_check = 0.0
    last_jiggle = time.time()
    last_cursor = cursor_pos()

    while True:
        try:
            if stopped(stop_event):
                log('收到停止指令，退出主循环')
                report('stopped', '')
                return
            keep_awake()
            try:
                if not win.Exists(0.05):
                    win = find_edge()
                    if not win:
                        time.sleep(3)
                        continue
            except Exception:
                win = find_edge()
                if not win:
                    time.sleep(3)
                    continue

            st = read_state(win)
            vjs = st['vjs']

            if challenge:
                if time.time() - last_challenge_check > 25:
                    last_challenge_check = time.time()
                    c = detect_challenge(win)
                    if not c:
                        log('安全验证已消失，恢复自动操作')
                        challenge = False
                        report('bound', '验证已完成，恢复自动操作')
                    else:
                        log('仍在安全验证中: %s（等待人工处理）' % c)
                time.sleep(5)
                continue

            if not vjs:
                no_vjs += 1
                if no_vjs in (5, 30):
                    log('警告: 播放器不在 (连续%d次)' % no_vjs)
                    save_shot('novjs')
                    report('noplayer', '播放器不在，正在重试')
                if no_vjs > 0 and no_vjs % 40 == 0 and refreshes < 3:
                    refreshes += 1
                    log('尝试刷新页面自恢复 (#%d)' % refreshes)
                    ensure_foreground(win)
                    try:
                        auto.SendKeys('{F5}')
                    except Exception:
                        pass
                    time.sleep(15)
                    want = load_idx()
                    if want is not None:
                        log('刷新后回到目录 %s' % want)
                        goto_video(win, want)
                        time.sleep(3)
                        st2 = read_state(win)
                        if 'vjs-paused' in (st2.get('vjs') or ''):
                            start_play(win, st2)
                time.sleep(3)
                continue
            no_vjs = 0
            refreshes = 0

            if st['dialog']:
                ensure_foreground(win)
                report('quiz', '正在处理课中弹题')
                try:
                    quiz_tries = handle_dialog_page(win, st['dlg_ctrl'], quiz_tries) or 0
                except Exception as e:
                    log('弹题处理异常 %r' % e)
                time.sleep(1.0)
                continue
            quiz_tries = 0

            if 'vjs-ended' in vjs:
                items = list_items(win)
                ci = current_index(items)
                log('播放结束 current=%s/%d' % (ci, len(items)))
                report('ended', ('第 %d 节结束，切换下一节' % (ci + 1)) if ci is not None else '本节结束')
                if ci is None:
                    time.sleep(6)
                    continue
                time.sleep(random.uniform(3.5, 13.0))
                if goto_video(win, ci + 1):
                    log('切换成功，等待加载')
                    play_clicks = 0
                    time.sleep(5)
                    ensure_foreground(win)
                    st2 = read_state(win)
                    if 'vjs-paused' in (st2.get('vjs') or ''):
                        time.sleep(random.uniform(1.5, 3.0))
                        start_play(win, st2)
                        last_play_click = time.time()
                else:
                    log('切换失败，稍后重试')
                    save_shot('switchfail')
                    time.sleep(10)
                continue

            if 'vjs-paused' in vjs:
                report('paused', '已暂停，正在恢复播放')
                if play_clicks >= 3:
                    log('连续 3 次点击无效，检查验证/弹窗')
                    save_shot('stuck')
                    c = detect_challenge(win)
                    if c:
                        log('检测到安全验证: %s —— 停止自动点击，等待处理' % c)
                        challenge = True
                        report('challenge', c)
                        for _ in range(3):
                            try:
                                winsound.Beep(880, 250)
                            except Exception:
                                break
                            time.sleep(0.2)
                    else:
                        log('未发现验证，可能是加载中，稍后重试')
                        play_clicks = 0
                        time.sleep(30)
                    continue
                if time.time() - last_play_click > random.uniform(24, 40):
                    ensure_foreground(win)
                    start_play(win, st)
                    last_play_click = time.time()
                    play_clicks += 1
                    log('恢复播放 (#%d)' % play_clicks)
                time.sleep(3)
                continue

            if 'vjs-playing' in vjs:
                if last_state != 'playing':
                    log('播放中')
                    last_state = 'playing'
                    play_clicks = 0
                    cur_idx = load_idx()
                    report('playing', ('第 %d 节' % (cur_idx + 1)) if cur_idx is not None else '播放中')
                if time.time() - last_idx_check > 60:
                    last_idx_check = time.time()
                    try:
                        ci = current_index(list_items(win))
                        if ci is not None:
                            save_idx(ci)
                    except Exception:
                        pass
                if time.time() - last_beat > 1200:
                    last_beat = time.time()
                    log('心跳: 仍在播放 current=%s' % load_idx())
                cur = cursor_pos()
                if cur != last_cursor:
                    last_cursor = cur
                    last_jiggle = time.time()
                elif time.time() - last_jiggle > random.uniform(280, 640):
                    last_jiggle = time.time()
                    try:
                        r = st['vjs_ctrl'].BoundingRectangle
                        user32.SetCursorPos(random.randint(r.left + 80, r.right - 80),
                                            random.randint(r.top + 80, r.bottom - 80))
                    except Exception:
                        pass
                time.sleep(random.uniform(2.6, 3.6))
                continue

            if last_state != 'other':
                log('未知状态 ' + vjs[:120])
                last_state = 'other'
            time.sleep(3)
        except Exception as e:
            log('主循环异常 %r' % e)
            time.sleep(3)


if __name__ == '__main__':
    main()
