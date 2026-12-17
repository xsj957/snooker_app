# -*- coding: utf-8 -*-
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
import win32com.client as w32
from win32com.gen_py import *  # noqa 确保ROT可用
try:
    import pythoncom
except Exception:
    pass

for prog in ('Word.Application', 'KWPS.Application', 'Kwps.Application'):
    try:
        app = w32.GetActiveObject(prog)
    except Exception:
        print('no running', prog)
        continue
    print('ATTACHED:', prog, 'docs=', app.Documents.Count)
    for d in list(app.Documents):
        print('  open:', d.Name)
        try:
            d.Close(0)  # wdDoNotSaveChanges
            print('  closed w/o save')
        except Exception as e:
            print('  close fail', repr(e)[:80])
    try:
        if app.Documents.Count == 0:
            app.Quit()
            print('app quit')
    except Exception as e:
        print('quit fail', repr(e)[:80])
