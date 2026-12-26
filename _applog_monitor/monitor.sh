#!/usr/bin/env bash
# 斯诺克大师国内APP logcat 错误监控
# 用法: bash monitor.sh   (前台运行; 在本会话里由 run_in_background 托管)
# 产物: raw.log(全量App日志) / errors.log(错误筛选, 含匹配后12行上下文)
# 说明: 按 UID 过滤, App 重启不受影响; 卸载重装后 UID 变化需重跑本脚本
PKG=com.supervisions.snookermastercn
DIR="$(cd "$(dirname "$0")" && pwd)"

# 等待 App 进程出现并解析 UID
UID_VAL=""
while [ -z "$UID_VAL" ]; do
  PID=$(adb shell pidof "$PKG" 2>/dev/null | tr -d '\r')
  if [ -n "$PID" ]; then
    UID_VAL=$(adb shell cat /proc/$PID/status 2>/dev/null | grep '^Uid' | awk '{print $2}')
  fi
  [ -z "$UID_VAL" ] && { echo "[monitor] waiting for $PKG ..."; sleep 2; }
done
echo "[monitor] start pid=$PID uid=$UID_VAL dir=$DIR"

ERR_RE=' [EF]/|EXCEPTION CAUGHT|was thrown|DioError|SocketException|HandshakeException|HttpException|Connection refused|Connection reset|Failed host lookup|NoSuchMethodError|Null check operator|Failed assertion|RangeError|FormatException|TimeoutException|UnsupportedError|Bad state|StateError|FATAL|ANR in|Beginning of crash|SIGSEGV|statusCode: [45][0-9][0-9]|"code":[1-9]'

adb logcat -v time --uid="$UID_VAL" \
  | tee "$DIR/raw.log" \
  | grep --line-buffered -Ei -A 12 "$ERR_RE" > "$DIR/errors.log"