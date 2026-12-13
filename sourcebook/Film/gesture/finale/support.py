"""Find the support contact separately on Rina's actual glove mesh."""
from pathlib import Path
import os, sys, datetime
DIR=Path(__file__).resolve().parent
ROOT=DIR.parents[1]
sys.path[:0]=[str(ROOT/'look'),str(ROOT/'performance/phrasing')]
if hasattr(os, 'add_dll_directory'):
    h=os.add_dll_directory('tool-bin')
import cradle
cradle.HERE=DIR
cradle.TAG='R'
def log(msg):
    with open(DIR/'HANDOFF.md','a',encoding='utf-8') as stream:
        print('-',datetime.datetime.now().astimezone().isoformat(timespec='seconds'),os.getpid(),msg,file=stream)
log('support.py 启动，CPU 1，理奈握麦手指三维求解，控制台输出。')
cradle.lap()
log('完成 support.npz。下一步做两手过渡与投影。已退出。')
