#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
小程序抓包工具 v1.0（mitmproxy 代理方案）
原理：手机与电脑同网（或 USB 共享网络）→ adb 把手机全局代理指向本机
      mitmproxy → 微信内打开小程序 → HTTPS 请求被解密记录。
注意：与 api_tool.py（logcat Dio 方案）不同，本工具专用于微信/小程序等
      非 Flutter 应用的抓包；首次使用需在手机安装 mitmproxy CA 证书。

用法：
  python devtools/capture_mp.py                 # 全自动：设代理 + 抓包 + 退出时还原
  python devtools/capture_mp.py --restore-only  # 仅还原手机代理（异常退出后用）
  python devtools/capture_mp.py --no-adb        # 只启动抓包代理（手机手动设代理）
  python devtools/capture_mp.py --ip 192.168.42.1 --port 8080

可选参数：
  --hosts    业务域名白名单，逗号分隔（默认: 测试/生产/预发三域名）
  --all-hosts 不过滤，记录手机全部 HTTPS 流量（噪音大，慎用）
  --ip       指定电脑对手机可达的 IP（多网卡/USB共享网络时必填）
  --port     代理端口（默认 8080）
  --out      JSONL 输出路径（默认 日志/小程序抓包-时间戳.jsonl）
  --hide-poll 终端不显示埋点/版本轮询接口（JSONL 仍完整记录）
"""

import argparse
import os
import socket
import subprocess
import sys
from datetime import datetime

# 输出重定向到文件时也逐行刷新（交互终端无影响）
try:
    sys.stdout.reconfigure(line_buffering=True)
except Exception:
    pass

_devtools_dir = os.path.dirname(os.path.abspath(__file__))
_project_root = os.path.dirname(_devtools_dir)
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

DEFAULT_HOSTS = "test.supervisions.cn,app.supervisions.cn,pre.supervisionsstore.com"
ADDON_PATH = os.path.join(_devtools_dir, "mitm_mp_addon.py")


# ============== 设备 / 网络检测 ==============

def adb(args, device=None, timeout=10):
    cmd = ["adb"] + (["-s", device] if device else []) + args
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    return r.stdout.strip(), r.stderr.strip(), r.returncode


def get_adb_device():
    out, _, rc = adb(["devices"])
    if rc != 0:
        return None
    for line in out.splitlines()[1:]:
        parts = line.split()
        if len(parts) >= 2 and parts[1] == "device":
            return parts[0]
    return None


def get_pc_ip():
    """取默认路由网卡 IP（手机连同一 WiFi 时就是这个）"""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except OSError:
        return None
    finally:
        s.close()


def ping_from_phone(ip, device=None):
    """连通性预检：手机能否访问电脑 IP（不通则抓不到包，提前给出指引）"""
    _, _, rc = adb(["shell", "ping", "-c", "1", "-W", "2", ip], device, timeout=8)
    return rc == 0


# ============== 代理设置 / 还原 ==============

def set_proxy(ip, port, device=None):
    out, err, rc = adb(["shell", "settings", "put", "global", "http_proxy", f"{ip}:{port}"], device)
    return rc == 0


def restore_proxy(device=None):
    adb(["shell", "settings", "put", "global", "http_proxy", ":0"], device)


# ============== 主流程 ==============

def main():
    ap = argparse.ArgumentParser(description="小程序 mitmproxy 抓包", add_help=True)
    ap.add_argument("--hosts", default=DEFAULT_HOSTS, help="业务域名白名单，逗号分隔")
    ap.add_argument("--all-hosts", action="store_true", help="不过滤域名，记录全部流量")
    ap.add_argument("--ip", help="电脑对手机可达的 IP（默认自动检测）")
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("-s", "--device", help="ADB 设备序列号（多设备时必填）")
    ap.add_argument("--no-adb", action="store_true", help="不操作 adb，仅启动代理")
    ap.add_argument("--restore-only", action="store_true", help="仅还原手机代理后退出")
    ap.add_argument("--out", help="JSONL 输出路径")
    ap.add_argument("--hide-poll", action="store_true", help="终端隐藏埋点/轮询接口")
    args = ap.parse_args()

    # --restore-only：急救模式，还原完就退出
    if args.restore_only:
        device = args.device or get_adb_device()
        if not device:
            print("未检测到 ADB 设备。请连好数据线并确认为『允许 USB 调试』后重试。")
            sys.exit(1)
        restore_proxy(device)
        print(f"✓ 已还原设备 {device} 的全局代理（手机恢复直连网络）")
        return

    device = None
    if not args.no_adb:
        device = args.device or get_adb_device()
        if not device:
            print("✗ 未检测到 ADB 设备。请：")
            print("  1) 用数据线连接手机，手机端选择『传输文件』模式")
            print("  2) 开发者选项中开启『USB 调试』，并允许本计算机调试")
            print("  3) 运行 adb devices 确认状态为 device")
            print("提示：也可先用 --no-adb 启动代理，再在手机 WiFi 设置里手动指定代理。")
            sys.exit(1)

    ip = args.ip or get_pc_ip()
    if not ip:
        print("✗ 无法自动检测电脑 IP，请用 --ip 手动指定（须为手机可达的网段）")
        sys.exit(1)

    out_path = args.out
    if not out_path:
        log_dir = os.path.join(_project_root, "日志")
        os.makedirs(log_dir, exist_ok=True)
        out_path = os.path.join(log_dir, f"小程序抓包-{datetime.now():%Y%m%d_%H%M}.jsonl")

    hosts = "" if args.all_hosts else args.hosts

    # 设置手机全局代理 + 连通性预检
    if not args.no_adb:
        if not set_proxy(ip, args.port, device):
            print("✗ 设置手机代理失败（检查 USB 调试授权）")
            sys.exit(1)
        print(f"✓ 已设置设备 {device} 全局代理 → {ip}:{args.port}")
        if not ping_from_phone(ip, device):
            print(f"⚠ 手机 ping 不通 {ip}，大概率抓不到包。两种解法：")
            print("   A) 让手机 WiFi 连到与电脑相同的网络（推荐）")
            print(f"   B) 手机开启『USB 共享网络』后重新运行，通常 --ip 192.168.42.1")
        print()
        print("首次使用请安装证书（只需一次）：")
        print(f"  1) 手机浏览器访问  http://mitm.it  → 下载 Android 证书")
        print("  2) 若页面打不开，说明代理不通，先解决上面的网络提示")
        print("  3) 手机需先设置锁屏密码，再到 设置→安全→更多安全设置→加密与凭据")
        print("     →安装证书→CA 证书，选择下载的证书文件")
        print("  4) 完成后重新打开微信进入小程序，本窗口即开始滚动接口")
        print("     （若小程序一直转圈/报网络错误 = 微信不信任用户证书，见脚本尾部排错说明）")
    else:
        print(f"仅启动代理（不操作 adb）。手机 WiFi 设置手动代理 → {ip}:{args.port}")

    print(f"\n抓到的小程序接口将写入: {out_path}")
    print("Ctrl+C 退出（会自动还原手机代理）\n" + "=" * 60)

    # 环境变量传给 addon（in-process 共享）
    os.environ["MP_TARGET_HOSTS"] = hosts
    os.environ["MP_OUT_PATH"] = out_path
    os.environ["MP_SHOW_POLL"] = "0" if args.hide_poll else "1"

    from mitmproxy.tools.main import mitmdump
    try:
        mitmdump([
            "--quiet",                                # 关掉 mitmproxy 自带全流量日志（噪音），只留 addon 摘要
            "--listen-host", "0.0.0.0",
            "--listen-port", str(args.port),
            "--set", "stream_large_bodies=1m",        # 视频等大体直接流式转发，不占内存
            "-s", ADDON_PATH,
        ])
    except KeyboardInterrupt:
        pass
    finally:
        print("\n" + "=" * 60)
        if not args.no_adb and device:
            restore_proxy(device)
            print(f"✓ 已还原设备 {device} 的全局代理")
        print(f"抓包文件: {out_path}")


if __name__ == "__main__":
    main()

# ============== 排错说明 ==============
# 1. 抓不到任何包          → 手机与电脑不在同一网络；用同 WiFi 或 USB共享网络(--ip)
# 2. 小程序报网络异常/转圈 → 微信不信任用户 CA 证书（部分新微信版本/机型）。
#    解法优先级：a) 手机开『USB共享网络』换网段重试
#              b) Root 机把证书装为系统证书（/system/etc/security/cacerts）
#              c) 改用 PC 微信 + 本机抓包（本工具 --no-adb 模式同样适用）
# 3. 只看到微信自家域名    → 小程序请求没走全局代理（个别机型），确认 WiFi 代理被覆盖
# 4. Ctrl+C 后手机断网     → 手动运行: python devtools/capture_mp.py --restore-only
