# -*- coding: utf-8 -*-
"""把 app.py 打包成单文件 exe。

用法：python build.py
产物：dist/智慧树助手.exe
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
NAME = '智慧树助手'


def run(cmd):
    print('>', ' '.join(cmd), flush=True)
    subprocess.check_call(cmd, cwd=ROOT)


def main():
    run([sys.executable, '-m', 'pip', 'install', '--upgrade', 'pyinstaller', 'uiautomation'])

    import uiautomation
    bin_dir = os.path.join(os.path.dirname(os.path.abspath(uiautomation.__file__)), 'bin')
    if not os.path.isdir(bin_dir):
        raise SystemExit('找不到 uiautomation 的 bin 目录：%s' % bin_dir)

    run([sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean', '--onefile',
         '--windowed', '--name', NAME,
         '--add-data', '%s;uiautomation/bin' % bin_dir,
         'app.py'])

    exe = os.path.join(ROOT, 'dist', NAME + '.exe')
    if not os.path.exists(exe):
        raise SystemExit('打包结束但没找到产物：%s' % exe)
    print('\n打包完成：%s' % exe)
    print('分发时只需要这一个文件；首次运行会在同目录生成 config.json。')


if __name__ == '__main__':
    main()
