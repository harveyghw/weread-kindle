#!/bin/sh
# 测试：停 pillow + awesome 后 weread 是否还被遮挡
PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:$PATH
LOG=/mnt/us/dash.log
say() { echo "$*"; echo "$(date '+%F %T') $*" >> "$LOG" 2>/dev/null; }

say "=== test-stop-framework ==="
# 检查 INIT_TYPE
if [ -d /etc/upstart ]; then
    INIT_TYPE="upstart"
elif [ -d /etc/init.d ]; then
    INIT_TYPE="sysv"
else
    INIT_TYPE="unknown"
fi
say "INIT_TYPE=$INIT_TYPE"

# 检查 awesome 进程
say "awesome running: $(pidof awesome 2>/dev/null || echo no)"
say "pillow running: $(pidof pillow 2>/dev/null || echo no)"

# 尝试停 pillow
lipc-set-prop com.lab126.pillow disableEnablePillow disable 2>&1
say "pillow disabled, rc=$?"

# 尝试 SIGSTOP awesome
killall -STOP awesome 2>&1
say "awesome STOPPED, rc=$?"

sleep 3
say "after stop: awesome=$(pidof awesome || echo no) pillow=$(pidof pillow || echo no)"

# 恢复
killall -CONT awesome 2>&1
lipc-set-prop com.lab126.pillow disableEnablePillow enable 2>&1
say "restored"
say "=== test done ==="
sync
