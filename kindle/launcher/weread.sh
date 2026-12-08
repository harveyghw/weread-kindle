#!/bin/sh
# Name: 微信读书
# Author: weread-kindle
# DontUseFBInk

# 第一次运行（比如用 USB 拷贝安装）时在本机生成 run.sh
[ -x /mnt/us/weread/run.sh ] || sh /mnt/us/weread/launcher/make-run.sh

# FW 5.16：只停 awesome（窗口管理器，导致主页遮挡），不停 pillow（状态栏，锁屏需要它触发原生屏保）。
# 这样 weread 全屏不被遮挡，且锁屏时 pillow 能触发原生屏保显示日历。
killall -STOP awesome 2>/dev/null

/mnt/us/weread/run.sh

# 退出时恢复 awesome（pillow 没停，不用恢复）
killall -CONT awesome 2>/dev/null
lipc-set-prop com.lab126.appmgrd start app://com.lab126.booklet.home 2>/dev/null
