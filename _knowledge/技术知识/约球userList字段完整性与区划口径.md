# 约球 userList 字段完整性与区划口径（2026-12-09 全国实测）

> 数据来源：`iter-v3.8.14约球功能/count_city_only_users_national.py` 全国 70 城抓取（参照表坐标），
> 报告：`iter-v3.8.14约球功能/全国约球用户地理位置统计-20261209_1136.html`，原始数据：同目录 `national_checkpoint.jsonl`。
> 校验：`iter-v3.8.14约球功能/verify_national_report.py` ALL PASS。全国去重用户 **800**。
> 📁 2026-12-10 归档：相关脚本/断点/报告已从项目根目录移入 `iter-v3.8.14约球功能/`，脚本按 `__file__` 同目录定位断点与报告，移动后已复跑校验 ALL PASS。

## 一、接口字段缺失实测（800 去重用户口径）

| 字段 | 缺失数 | 缺失率 | 判定 |
|------|--------|--------|------|
| cityCode | 800 | 100% | **缺陷候选**：city 有值 797 人但 cityCode 全空；provinceCode/countyCode/townCode 均随名称有值，独 cityCode 恒空 |
| noticeReadTime | 301 | 37.6% | 业务语义（未读公告），非缺陷 |
| county / countyCode | 124 | 15.5% | = 118 断层 + 3 city_only + 3 无定位，见区划口径 |
| town / townCode | 20 | 2.5% | 同上分解 |
| city / province / provinceCode / locationDesc | 3 | 0.4% | 完全无定位 3 人（从未授权或位置被清） |
| 其余 22 字段 | 0 | 0% | 正常 |

## 二、区划口径（写用例/判 bug 必读）

1. **无区地级市不算断层**：东莞、中山、儋州、嘉峪关为不设区的地级市，直管镇/街道。
   `town 有值 + county 空` 在这些城市是**正确区划**（实测样本：东莞市-麻涌镇、中山市-南头镇）。
   **全国实测归因：118 条断层 = 东莞市 88 + 中山市 30，全部为无区城市，真·解析丢失 0 条。**
2. **归因必须按用户自报 city，不能按查询城市**：distance 列表跨城返回，深圳查询命中的 39 条"断层"实为东莞/中山用户。按查询城市归因会误报 bug。
3. **港澳粒度差异待产品确认**：澳门 3 人 city_only（city=澳门特别行政区、无 county/town）；
   澳门法定分区为堂区、港澳无内地"区/县"映射，可能是境外区划粒度设计而非解析丢失。
4. 地理三级字段与编码字段缺失数完全同步（county↔countyCode、town↔townCode），说明名称与编码同源写入，丢失发生在解析环节而非编码映射环节。

## 三、翻页 bug 复测结论

本次 70/70 城**全量抓完、total 首末稳定、零卡死**（最大城 374 条/8 页）。
此前广州/深圳坐标的 pageNo 翻页卡死 bug **本次未复现**——疑似服务端已修或触发条件与坐标/数据量相关，见 [[challenge-userlist-guangzhou-pagination-bug]] 记忆更新。

## 四、复用入口

- 重跑/续跑：`API_TOKEN=<token> python iter-v3.8.14约球功能/count_city_only_users_national.py`（断点续抓；FRESH=1 全量重抓）
- 校验：`python iter-v3.8.14约球功能/verify_national_report.py [html路径]`
- 广东 6 城：`python iter-v3.8.14约球功能/count_city_only_users_gd.py`（HTML 输出到脚本所在目录）
- 单点复测：`python iter-v3.8.14约球功能/count_city_only_users.py`
- 昵称脱敏统计：`python iter-v3.8.14约球功能/count_masked_nickname.py`
- ⚠️ 脚本、`national_checkpoint.jsonl`、HTML 报告**必须保持同目录**，否则续抓与校验会找不到文件。
- 坐标来源：[[全国城市经纬度坐标参照表]]（70 城，WGS-84 市中心）
