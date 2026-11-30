# API 抓包规范（无需 root、无需 Reqable）

## 核心方法：adb logcat + Python requests

本 App 使用 Flutter + Dio HTTP 库，**默认开启调试日志**，可通过 `adb logcat` 直接抓取完整接口信息，无需任何抓包工具。

## 1. 实时查日志（类似 tail -f）

```bash
# 实时流式查看 App 网络请求（Ctrl+C 停止）
adb logcat | grep "flutter.*\[DIO\]"

# 只看请求 URL
adb logcat | grep "DIO.*uri:"

# 只看请求方法
adb logcat | grep "DIO.*method:"

# 只看请求参数
adb logcat | grep "DIO.*data:"

# 只看响应内容
adb logcat | grep "Response Text"

# 只看特定接口
adb logcat | grep "test.supervisions.cn"
```

## 2. 获取完整请求信息（用于 Python 复现）

```bash
# 清空日志 → 重启 App → 抓取 → 保存
adb logcat -c
adb shell am force-stop com.supervisions.snookermastercn
adb shell am start -n com.supervisions.snookermastercn/.MainActivity
sleep 15
adb logcat -d | grep "flutter.*\[" > app_log.txt
```

## 3. 从日志提取关键信息

从 `app_log.txt` 可提取：
- **API 域名**: `https://test.supervisions.cn`
- **接口 URL**: `DIO] uri:` 行
- **请求方法**: `DIO] method:` 行（全部为 POST）
- **请求参数**: `DIO] data:` 行（JSON 格式）
- **认证 Token**: `DIO]  Authorization:` 行（JWT）
- **refresh_token**: `DIO]  refresh_token:` 行

## 4. 用 Python 获取完整响应（v3.2 语义，2026-09-28 起）

logcat 对**大响应（>4000 字符）会截断**（Android logcat 单行限制）。工具 v3.2 的响应来源策略：

| 来源徽章 | 含义 | 响应体取自 | status/耗时取自 |
|---------|------|-----------|----------------|
| （无徽章）logcat | 捕获响应完整 | logcat 原文（真实） | Dio 响应段 status-code 头 / 行首时间戳差 |
| CAP+REPLAY | 捕获完整且重放成功 | logcat 原文 | 重放实测 |
| REPLAY | 捕获缺失/截断，重放成功 | 重放响应 | 重放实测 |
| TRUNC | 捕获截断且重放被拒 | 截断原文（仅供参考） | 推断 |
| DIFF 徽章 | 重放响应 ≠ 抓包响应 | **以抓包为准** | — |
| POLLUTED 徽章 | 请求体混入系统日志（历史数据） | — | — |
| 200? 徽章 | status 为 logcat 推断值，非实测 | — | — |

**重放闸门**（2026-11-30 起已按用户要求全部解除）：
- 原"绝对禁放"（buyitUseComboV3/appPostVideoRefund/deleteAccount/wechatLogin/loginBoxAfterScanningQrCode）与"生产禁放"（埋点、幂等写、未知接口）**均已放开**：抓到的接口一律允许二次请求
- 副作用接口重放 = 再执行一次真实操作，后端一般返回"已处理/不存在"类错误码——重放响应**不能**当作 App 当次收到的响应记入测试结果（见 4.1 提醒）；UI 重放备注仍标注"副作用接口"提醒语义
- 仍会拒发的只剩**物理不可复现**场景：请求体被污染/不配平/带尾巴、uri 疑似截断、App 侧 DioException
- `--no-replay` 仍是完全关闭重放的唯一开关；`--replay-allow /path` 已无必要（默认全放）
- **401 兜底（2026-11-30 起）**：重放用的是抓包当时的 token，若 App 在此期间轮换/刷新过
  token（或抓包时 header 行被 logcat 截断），刷新行就会**概率性**返回
  `{"code":401,"message":"无效的授权token"}`。工具现持续登记每台设备 logcat 里最新捕获的
  Authorization（不分接口、含隐藏请求），重放遇 401 自动换最新 token 重试一次，
  成功则响应备注"抓包token已失效，已用最新捕获token重放"。
  重试仍 401 = 连最新 token 都失效（App 侧登录态已过期，需回 App 操作一下重新捕获）
- 想让完整版工具对所有接口都做二次请求（含捕获完整的小接口）：`--replay-mode always`
- 重放只发**捕获到的原始 headers**，不注入工具全局 token（公开接口重放 != 抓包的根因之一）

**混合分级重放决策（--replay-mode auto，默认）**：历史画像存于 `devtools/api_profile.json`
（每接口: 尺寸 p95/max、样本数、截断次数、重放次数、分级），30 天 TTL：

| 当次捕获 | 历史画像 | 动作 | 行来源 |
|---------|---------|------|--------|
| 完整 | small（max<3500B 且截断率≤20%） | 零重放 | logcat（status 取捕获头 statusCode，耗时取行首时间戳差） |
| 完整 | large / unstable | 主动重放 | CAP+REPLAY（+DIFF 校验） |
| 完整 | 未知 | 零重放，记尺寸学习 | logcat |
| 截断/丢失 | 任意 | 必重放 | REPLAY |

- `--replay-mode reactive` = 仅捕获不完整时重放；`always` = 允许即重放（旧行为）
- 画像安全优先级最低: DENY/TEST_ONLY 名单已解除不再拦截；仅 --no-replay 永远优先
- UI: 行徽章 `LG`(历史大响应) / `UNST`(高截断率)；Headers 页 History Profile 行展示 p95/样本/截断/重放

**回归测试**: `python devtools/test_state_machine.py`（17 条合成 logcat fixture，无需真机）

## 4.1 接口记录：/mp/app/deleteAlias（预发布环境）

| 项目 | 内容 |
|------|------|
| **URL** | `https://pre.supervisionsstore.com/mp/app/deleteAlias` |
| **环境** | 预发布（pre），对应预发库 `47.112.30.64:3306/supervisions`（见 database.md） |
| **记录日期** | 2026-10-10 |
| **业务含义** | 删除别名（具体业务待与开发确认） |
| **重放配置** | 已内置于 `api_tool_lite.py` 的 `EXTRA_REPLAY_ALLOW`，跑精简版即自动重放该接口 |
| **临时追加方式** | `python devtools/api_tool_lite.py --replay-allow /mp/app/xxx` |

> ⚠️ **写操作重放提醒**：deleteAlias 是删除类操作。App 自己已完成第一次删除，工具重放拿到的是
> **"第 2 次执行"的响应**（如"记录不存在/已删除"类错误码），适合看响应结构与错误码，
> **不能**当作 App 当次收到的响应体来记测试结果。如需 App 当次真实响应，用 Reqable 代理抓包看。
> 后续同类"点名为看响应而重放"的写接口，都加到 `EXTRA_REPLAY_ALLOW` 即可（永久生效）。

## 5. 注意事项

- **logcat 够用场景**: 小响应（用户信息、盒子状态、版本检查等 <1000 字符的接口）
- **必须用 Python 场景**: 大响应（对手列表、视频列表等 >4000 字符的接口），logcat 会截断
- **Token 有效期**: JWT Token 有过期时间，过期后需重新从 logcat 抓取
- **环境区分**: 当前连接测试服务器 `test.supervisions.cn`，生产环境域名不同
- **发现新接口**: 在 App 上操作到目标页面时，实时 logcat 会打印新接口 URL
- **隐藏接口匹配**: 精确路径或子路径边界（`/mp/user/info` 不再误隐 `/mp/user/infoV2`）

## 关键认知

> **logcat 负责发现接口与真实响应体，Python 重放负责补全完整响应与真实元数据；两者都在时以抓包为准并做一致性比对。**
> 遇到 App 显示的数据与脚本查询结果不一致时（如比赛场数），
> 说明 App 调用了另一个接口——用实时 logcat 找出它。
> 看到 DIFF 徽章 = 服务端状态在抓包与重放之间已变化（如券余额、列表排序），属预期，以抓包值写用例。
