# -*- coding: utf-8 -*-
"""智慧树助手：双击即用的图形界面。

自动化逻辑全部在 course.py，本文件只做四件事：
1. 界面与状态展示
2. 后台线程启动 / 停止
3. 崩溃自恢复（替代 watchdog.ps1）
4. 滚轮坐标标定（换机器时唯一需要重新标定的参数）
"""
import ctypes
import os
import queue
import threading
import time
import tkinter as tk
from tkinter import scrolledtext, ttk

import course
import uiautomation as auto

BG = '#f4f5f7'
CARD = '#ffffff'
BORDER = '#d8dee4'
TEXT = '#1f2328'
MUTED = '#656d76'
GREEN = '#1a7f37'
RED = '#cf222e'
AMBER = '#9a6700'
BLUE = '#0969da'

STATUS = {
    'idle': ('就绪', MUTED),
    'search': ('正在查找 Edge 窗口…', AMBER),
    'bound': ('已绑定浏览器', BLUE),
    'playing': ('播放中', GREEN),
    'paused': ('已暂停，正在恢复', AMBER),
    'quiz': ('正在处理课中弹题', BLUE),
    'challenge': ('等待人工完成验证', RED),
    'noplayer': ('播放器未就绪', AMBER),
    'ended': ('本节结束，切换下一节', BLUE),
    'stopped': ('已停止', MUTED),
    'error': ('运行异常', RED),
}

HINT = '使用前：在 Edge 中打开智慧树课程页，停在要播放的一节，目录保持展开；开始后请勿移动鼠标或切换窗口。'


class App:
    def __init__(self, root):
        self.root = root
        self.q = queue.Queue()
        self.stop_event = threading.Event()
        self.worker = None
        self.log_pos = os.path.getsize(course.LOG) if os.path.exists(course.LOG) else 0
        self.state_key = 'idle'

        course.STATE_HOOK = self._on_state
        self._build()
        self._set_running(False)
        self.root.after(150, self._drain)
        self.root.after(500, self._tail)

    # ---------- 界面 ----------

    def _build(self):
        self.root.title('智慧树助手')
        self.root.configure(bg=BG)
        self.root.minsize(560, 400)
        self.root.geometry('900x640')
        self._sync_dpi()
        self._styles()

        wrap = tk.Frame(self.root, bg=BG, padx=16, pady=14)
        wrap.pack(fill='both', expand=True)

        tk.Label(wrap, text='智慧树课程自动播放', bg=BG, fg=TEXT,
                 font=('Microsoft YaHei UI', 15, 'bold')).pack(anchor='w')
        self.lbl_hint = tk.Label(wrap, text=HINT, bg=BG, fg=MUTED, justify='left', anchor='w',
                                 wraplength=860, font=('Microsoft YaHei UI', 9))
        self.lbl_hint.pack(anchor='w', fill='x', pady=(6, 12))
        wrap.bind('<Configure>', self._on_resize)

        card = tk.Frame(wrap, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        card.pack(fill='x')
        inner = tk.Frame(card, bg=CARD, padx=16, pady=14)
        inner.pack(fill='x')

        row = tk.Frame(inner, bg=CARD)
        row.pack(fill='x')
        tk.Label(row, text='状态', bg=CARD, fg=MUTED,
                 font=('Microsoft YaHei UI', 9)).pack(side='left')
        self.lbl_state = tk.Label(row, text='就绪', bg=CARD, fg=MUTED,
                                  font=('Microsoft YaHei UI', 13, 'bold'))
        self.lbl_state.pack(side='left', padx=(10, 0))

        self.lbl_detail = tk.Label(inner, text='', bg=CARD, fg=MUTED, anchor='w',
                                   font=('Microsoft YaHei UI', 10))
        self.lbl_detail.pack(fill='x', pady=(6, 0))

        btns = tk.Frame(wrap, bg=BG)
        btns.pack(fill='x', pady=12)
        self.btn_start = ttk.Button(btns, text='开始播放', style='Primary.TButton',
                                    command=self.start)
        self.btn_stop = ttk.Button(btns, text='停止', style='Plain.TButton', command=self.stop)
        self.btn_cal = ttk.Button(btns, text='标定滚轮位置', style='Plain.TButton',
                                  command=self.calibrate)
        for b in (self.btn_start, self.btn_stop, self.btn_cal):
            b.pack(side='left', padx=(0, 8))

        self.lbl_cal = tk.Label(wrap, text='', bg=BG, fg=MUTED, anchor='w',
                                font=('Microsoft YaHei UI', 9))
        self.lbl_cal.pack(fill='x', pady=(0, 8))

        self.txt = scrolledtext.ScrolledText(wrap, width=1, height=13, bg='#ffffff', fg=TEXT,
                                             relief='flat', highlightbackground=BORDER,
                                             highlightthickness=1, font=('Consolas', 9),
                                             state='disabled', wrap='none')
        self.txt.pack(fill='both', expand=True)
        self._append('日志输出：' + course.LOG)

        self.root.protocol('WM_DELETE_WINDOW', self._close)

    def _sync_dpi(self):
        """让 Tk 的字体度量与进程的实际 DPI 一致，否则布局会小于渲染结果。"""
        try:
            dpi = ctypes.windll.user32.GetDpiForWindow(self.root.winfo_id())
            if not dpi:
                dpi = ctypes.windll.user32.GetDpiForSystem()
            if dpi:
                self.root.tk.call('tk', 'scaling', dpi / 72.0)
        except Exception:
            pass

    def _on_resize(self, event):
        self.lbl_hint.configure(wraplength=max(200, event.width - 8))

    def _styles(self):
        st = ttk.Style()
        try:
            st.theme_use('clam')
        except Exception:
            pass
        st.configure('Primary.TButton', background=GREEN, foreground='#ffffff',
                     bordercolor=GREEN, lightcolor=GREEN, darkcolor=GREEN,
                     borderwidth=1, relief='flat', padding=(18, 8),
                     font=('Microsoft YaHei UI', 10))
        st.map('Primary.TButton',
               background=[('disabled', '#93bda1'), ('pressed', '#145c28'), ('active', '#166b2d')],
               foreground=[('disabled', '#f2f7f3'), ('active', '#ffffff')],
               lightcolor=[('disabled', '#93bda1'), ('active', '#166b2d')],
               darkcolor=[('disabled', '#93bda1'), ('active', '#166b2d')])
        st.configure('Plain.TButton', background='#ffffff', foreground=TEXT,
                     bordercolor=BORDER, lightcolor='#ffffff', darkcolor='#ffffff',
                     borderwidth=1, relief='flat', padding=(18, 8),
                     font=('Microsoft YaHei UI', 10))
        st.map('Plain.TButton',
               background=[('disabled', '#f2f3f5'), ('active', '#eef1f4')],
               foreground=[('disabled', '#a5abb3'), ('active', TEXT)],
               lightcolor=[('disabled', '#f2f3f5'), ('active', '#eef1f4')],
               darkcolor=[('disabled', '#f2f3f5'), ('active', '#eef1f4')])

    def _append(self, text):
        if not text:
            return
        self.txt.configure(state='normal')
        self.txt.insert('end', text if text.endswith('\n') else text + '\n')
        self.txt.see('end')
        self.txt.configure(state='disabled')

    def _set_running(self, running):
        self.btn_start.configure(state='disabled' if running else 'normal')
        self.btn_stop.configure(state='normal' if running else 'disabled')
        self.btn_cal.configure(state='disabled' if running else 'normal')

    def _show(self, key, detail=''):
        label, color = STATUS.get(key, (key, TEXT))
        self.state_key = key
        self.lbl_state.configure(text=label, fg=color)
        self.lbl_detail.configure(text=detail or '')

    # ---------- 线程与状态 ----------

    def _on_state(self, key, detail):
        self.q.put((key, detail))

    def _drain(self):
        try:
            while True:
                key, detail = self.q.get_nowait()
                if key == 'done':
                    self._set_running(False)
                    if self.state_key != 'error':
                        self._show('idle')
                else:
                    self._show(key, detail)
                    if key in ('stopped', 'error'):
                        self._set_running(False)
        except queue.Empty:
            pass
        self.root.after(150, self._drain)

    def _tail(self):
        try:
            if os.path.exists(course.LOG):
                size = os.path.getsize(course.LOG)
                if size < self.log_pos:
                    self.log_pos = 0
                if size > self.log_pos:
                    with open(course.LOG, 'r', encoding='utf-8', errors='replace') as f:
                        f.seek(self.log_pos)
                        data = f.read()
                        self.log_pos = f.tell()
                    self._append(data)
        except Exception:
            pass
        self.root.after(500, self._tail)

    def _run(self):
        # uiautomation 在非主线程必须显式初始化 COM，否则读取控件树会直接失败
        with auto.UIAutomationInitializerInThread():
            while not self.stop_event.is_set():
                try:
                    course.main(self.stop_event)
                    break
                except Exception as e:
                    self.q.put(('error', '运行异常，5 秒后自动重启：%r' % e))
                    for _ in range(50):
                        if self.stop_event.is_set():
                            break
                        time.sleep(0.1)
        self.q.put(('done', ''))

    # ---------- 操作 ----------

    def start(self):
        if self.worker and self.worker.is_alive():
            return
        self.stop_event = threading.Event()
        self.log_pos = os.path.getsize(course.LOG) if os.path.exists(course.LOG) else 0
        self._set_running(True)
        self._show('search', '正在查找 Edge 窗口…')
        self.worker = threading.Thread(target=self._run, daemon=True)
        self.worker.start()

    def stop(self):
        self.stop_event.set()
        self._show('stopped', '正在停止…')

    def calibrate(self):
        self.btn_cal.configure(state='disabled')
        self._show('idle', '3 秒后记录鼠标位置，请把鼠标移到左侧章节目录中部')
        self.root.after(3000, self._record_hover)

    def _record_hover(self):
        x, y = course.cursor_pos()
        cfg = course.load_config()
        cfg['dir_hover'] = [x, y]
        course.DIR_HOVER = (x, y)
        ok = course.save_config(cfg)
        msg = '已记录滚轮位置 (%d, %d)' % (x, y)
        self.lbl_cal.configure(text=msg + ('' if ok else '（写入 config.json 失败，仅本次生效）'),
                               fg=GREEN if ok else RED)
        self._append(msg)
        self.btn_cal.configure(state='normal')
        self._show('idle', '标定完成，可以开始播放')

    def _close(self):
        self.stop_event.set()
        self.root.after(200, self.root.destroy)


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == '__main__':
    main()
