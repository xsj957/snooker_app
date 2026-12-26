# -*- coding: utf-8 -*-
"""按前端关键字筛选分享失败日志, 保留上下文, 脱敏后导出 txt."""
import re, datetime, io, os

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "raw.log")
TS = datetime.datetime.now().strftime("%Y%m%d_%H%M")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "分享失败日志-脱敏-%s.txt" % TS)

lines = io.open(SRC, encoding="utf-8", errors="replace").read().splitlines()

KEY = re.compile(
    r"VideoUpload|TVCUpload|TVC-Client|TXVideoPublish|videoUpload|"
    r"Null' is not a subtype|there is existing publish task|preUpload is already|"
    r"getSignature|parseFinishRsp|FinishUploadUGC|uploadCosVideo (begin|finish)|"
    r"videoFileId|upload cost Time"
)
FAIL = re.compile(r"分享任务失败")

idx = set()
for i, ln in enumerate(lines):
    if KEY.search(ln):
        lo, hi = (i - 30, i + 6) if FAIL.search(ln) else (i - 6, i + 6)
        for j in range(max(0, lo), min(len(lines), hi + 1)):
            idx.add(j)

# 脱敏
REDACT = [
    (re.compile(r"(Authorization:\s*)\S+"), r"\1[REDACTED_JWT]"),
    (re.compile(r"(refresh_token:\s*)\S+"), r"\1[REDACTED]"),
    (re.compile(r'("secretId":")[^"]*(")'), r"\1[REDACTED]\2"),
    (re.compile(r'("secretKey":")[^"]*(")'), r"\1[REDACTED]\2"),
    (re.compile(r'("token":")[^"]*(")'), r"\1[REDACTED]\2"),
    (re.compile(r'("storageSignature":")[^"]*(")'), r"\1[REDACTED]\2"),
    (re.compile(r'("verify_content":")[^"]*(")'), r"\1[REDACTED]\2"),
    (re.compile(r'(vodSessionKey["\s:=]+)[A-Za-z0-9+/=]{20,}'), r"\1[REDACTED]"),
    (re.compile(r"(q-ak=)[^&\s]+"), r"\1[REDACTED]"),
    (re.compile(r"(q-signature=)[^&\s]+"), r"\1[REDACTED]"),
    (re.compile(r"(x-cos-security-token:\s*)\S+"), r"\1[REDACTED]"),
    # getSignature 响应 data 为 base64 上传签名(内嵌 SecretId), 整体脱敏
    (re.compile(r'(\[DIO\] \{"code":0,"data":")[A-Za-z0-9+/=]{40,}(")'), r"\1[REDACTED_SIGNATURE]\2"),
]
def clean(s):
    for rx, rep in REDACT:
        s = rx.sub(rep, s)
    return s

ordered = sorted(idx)
blocks, cur = [], []
for j in ordered:
    if cur and j != cur[-1] + 1:
        blocks.append(cur); cur = []
    cur.append(j)
if cur:
    blocks.append(cur)

n_fail = sum(1 for l in lines if FAIL.search(l))
n_exist = sum(1 for l in lines if "there is existing publish task" in l)
n_fileid = sum(1 for l in lines if "videoFileId:" in l)

header = """================================================================================
斯诺克大师国内APP 视频分享失败 原始日志导出（脱敏）
设备: vivo V2405A / Android 16   包名: com.supervisions.snookermastercn   v1.0.3
环境: SIT test.supervisions.cn   采集: adb logcat --uid (按UID过滤)
导出时间: %s
脱敏说明: Authorization/JWT、refresh_token、COS secretId/secretKey/token、
          storageSignature、vodSessionKey、verify_content、q-ak/q-signature、
          x-cos-security-token 已替换为 [REDACTED]；保留 videoId/fileId/deviceSn/
          userId 等业务标识以便定位。
--------------------------------------------------------------------------------
【关键字命中统计】(前端给定关键字)
  VideoUpload=%d  TVCUpload=%d  TVC-Client=%d  videoUpload(小写,仅俱乐部字段)=%d
  FTXUGCPublishPlugin=0  NullPointerException=0  PlatformException=0
  cannot be instantiated=0  Caused by=0
【四类失败判定】
  1 腾讯云上传失败: 否。errCode=0/vodErrCode=0/cosErrCode='' , FinishUploadUGC Suc,
    共 %d 次上传成功并返回 fileId（但结果被 Flutter 丢弃, 成为孤儿文件）。
  2 网络连接失败: 否（分享链路）。getSignature 全部 HTTP200/code0, COS 上传成功。
    无关噪声: Firebase(googleapis) SocketTimeout、极光 recv abort, 与分享无关。
  3 原生插件异常: 否（无 NPE/PlatformException/实例化失败/FTXUGCPublishPlugin 日志）。
    唯一原生 E 为 TXVideoPublish "there is existing publish task"(%d 次)=SDK 单例占用,
    属状态/逻辑问题, 非崩溃或实例化异常。
  4 后端发布接口失败: 否。全程未发出任何 分享/动态提交 请求（DIO uri 无 submit 接口）,
    Flutter 在空值强转处即中断, 未走到提交。
【根因】Dart 层: [VideoUpload] 分享任务失败 type 'Null' is not a subtype of type
  'FutureOr<int>'（共 %d 次）。TXVodPublish 单例在已有 publish/preUpload 任务时返回
  null, Flutter 未判空直接强转 FutureOr<int> 抛错→分享判失败; 在途任务稍后上传成功但
  fileId 被丢弃、不提交; 出错后未 cancel/释放单例→每次重试必失败(死循环)。
  注: App 仅打印错误消息, 未输出 Dart 堆栈(#0...), 故无完整 stack 可保留。
================================================================================

""" % (TS,
       sum(1 for l in lines if "VideoUpload" in l),
       sum(1 for l in lines if "TVCUpload" in l),
       sum(1 for l in lines if "TVC-Client" in l),
       sum(1 for l in lines if "videoUpload" in l),
       n_fileid, n_exist, n_fail)

with io.open(OUT, "w", encoding="utf-8") as f:
    f.write(header)
    for b in blocks:
        f.write("---- raw.log L%d-L%d ----\n" % (b[0] + 1, b[-1] + 1))
        for j in b:
            f.write(clean(lines[j]) + "\n")
        f.write("\n")

print("OUT=%s" % OUT)
print("blocks=%d lines=%d fail=%d exist=%d fileid=%d" % (len(blocks), len(ordered), n_fail, n_exist, n_fileid))