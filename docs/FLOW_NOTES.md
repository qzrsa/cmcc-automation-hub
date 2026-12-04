# 流量 Widget 说明

摘自 mli84 上游文档，完整字段与排障见 [CLI_UPSTREAM.md](CLI_UPSTREAM.md)。

## 数据流

Mac 上 `cmcc_flow.py` 复用 `cmcc_session.py` 落盘的会话（8 小时窗口，通常无需重抓包），
调用 `clientaccess.10086.cn` 的 `newPlanRemainQry` 接口，归一化后写入 Scriptable 的 iCloud 目录：

```
~/Library/Mobile Documents/iCloud~dk~simonbs~Scriptable/Documents/
  flow_<尾号>.json                 # 固定名，兼容旧脚本
  flow_<尾号>_<epoch>.json         # 带时间戳快照，Widget 优先读最新
  flow.js                          # 每轮自动同步
  flow_bg_<尾号>.jpg               # 可选：透出壁纸的背景图
```

同一个文件名反复原地覆盖时，手机 iCloud 副本可能卡在 0 字节；换新文件名才能重新下载。
24 小时前的轮转文件会自动清理。

## 安装

1. iPhone 安装 Scriptable 并打开一次；
2. `python cmcc_flow.py --install-launchd` 加载 launchd（每 15 分钟，00:00-07:00 跳过）并同步 `flow.js`；
3. 桌面添加 Scriptable 小组件，Script 选 `flow.js`，Parameter 填手机尾号。

## 显示口径

- 只统计通用流量（`flowtype=0`），定向流量不展示；
- 接口一条发放记录就是一行，不按 `planID` 合并；
- 按**扣缴顺序**排序：先按流量等级（日包/7天包/周末包等限时档整档优先），等级内先到期先用；
  主套餐的 `expireDate` 是合同到期，排在后面；
- 已用尽或已过期的包不展示；
- 中号显示总量环 + 各包彩色分段环 + 前 3 个包；大号显示全部包与近 7 天日均。

推送：剩余低于 10% 或 1 GB 每天一条；某包用完推一次；连续失败 3 次推一次。

## 排障

Widget 每轮追加一行日志：

```bash
tail -20 ~/Library/Mobile\ Documents/iCloud~dk~simonbs~Scriptable/Documents/flow_widget_<尾号>.log
```

- `MISS ... dl:Error`：Widget 跑了但 iCloud 下载失败；
- `dir=[flow_*.json.icloud]`：文件只在云端没落地；
- `exists=true raw=0`：文件在却读不出来，此时显示本地缓存快照；
- `src=` 一直停在旧文件：iCloud 目录元数据未同步；
- 版本标记 `v5` 停在旧值：手机仍跑老 `flow.js`，正常由 Mac 每轮自动补拷。

离线自检：`python cmcc_flow.py --self-test`（使用 `fixtures/flow_sample.json`）。
