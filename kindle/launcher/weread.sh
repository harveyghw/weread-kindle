#!/bin/sh
# Name: 微信读书
# Author: weread-kindle
# DontUseFBInk

# 第一次运行（比如用 USB 拷贝安装）时在本机生成 run.sh
[ -x /mnt/us/weread/run.sh ] || sh /mnt/us/weread/launcher/make-run.sh

# FW 5.16 上 run.sh 的 INIT_TYPE 判断可能不走 upstart 分支，导致 pillow/awesome 没停、主页遮挡 weread。
# 这里在 run.sh 前主动停掉 pillow + awesome，保证 weread 全屏；run.sh 退出时会恢复（CONT awesome + enable pillow）。
lipc-set-prop com.lab126.pillow disableEnablePillow disable 2>/dev/null
killall -STOP awesome 2>/dev/null

/mnt/us/weread/run.sh

# 双保险：run.sh 退出后确保 awesome 恢复、pillow 恢复（息屏走原生日历屏保需要框架活着）
killall -CONT awesome 2>/dev/null
lipc-set-prop com.lab126.pillow disableEnablePillow enable 2>/dev/null
lipc-set-prop com.lab126.appmgrd start app://com.lab126.booklet.home 2>/dev/null
