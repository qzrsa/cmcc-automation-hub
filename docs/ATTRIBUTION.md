# 来源与整合映射

三个上游仓库同源，功能互补，合并为单一项目。整合基线：`Rain520/cmcc-daily@213458e`（1.6.10）。

| 来源 | 本地基线 | 保留内容 |
| --- | --- | --- |
| `yupaiLy/cmcc-auto-checkin` | `b2cef5b` | 活动接口逻辑；其脚本是 mli84 与新仓库的公共祖先 |
| `mli84/cmcc-auto-checkin` | `8371045` | 会话现签、流量 Widget、Actions 模板凭证、风控处理 |
| `Rain520/cmcc-daily` | `213458e` | 网页应用、调度器、Docker、备份与测试 |

## 文件级映射

| 类别 | 来源 | 目标 |
| --- | --- | --- |
| 网页应用 / 调度 / 存储 / 模板 | Rain520 | `cmcc_app/`、`tests/`、`tools/`、`compose*.yaml`、`Dockerfile` |
| 深度改造的 5 个脚本 | Rain520 | `cmcc_sign.py`、`cmcc_wed.py`、`cmcc_rate.py`、`cmcc_fee.py`、`cmcc_seckill.py`、`cmcc_extra.py` |
| 自动现签会话 | mli84 | `cmcc_session.py` |
| 流量 Widget | mli84 | `cmcc_flow.py`、`flow.js`、`fixtures/`、`test_flow_widget.mjs` |
| 新增活动 | mli84（同 yupaiLy） | `cmcc_seed.py`、`cmcc_gold.py`、`liaoning/`、`docs/liaoning.md` |
| 定时任务 | mli84 | `.github/workflows/cmcc.yml`（动作版本与 Python 版本对齐本仓库） |
| 详细原始说明 | mli84 | `docs/CLI_UPSTREAM.md` |

## 整合适配（非简单拷贝）

1. **状态目录隔离**：`cmcc_session.py`、`cmcc_flow.py`、`cmcc_seed.py` 的隐藏状态文件，在 `CMCC_DATA_DIR` 存在时改存 `<数据目录>/session/`，独立命令行仍留在脚本目录。避免容器重建丢失与多账号串用。
2. **结果协议接入**：`cmcc_app/results.py` 新增 `mark_task(task, ...)`，只在 worker 正以该任务运行时标记；因此 `cmcc_sign.py --seed/--gold` 串联调用不会污染主签到结果。三个新活动脚本均接入该钩子。
3. **登录失败状态**：mli84 用模块级 `_LOGIN_DEAD` 防重复登录；本仓库改为挂在 `Config` 实例上，避免同一进程内多账号/多轮任务残留。
4. **凭证模板**：`Config.session_template` 同时支持 `config.json` 对象与 `CMCC_SESSION_TEMPLATE` JSON 环境变量；非法 JSON 只告警不中断。
5. **推送摘要**：`cmcc_sign.py` 移植 `summarize()`，推送只保留签到结果、到账奖品与异常，完整清单留在日志。
6. **网页任务注册**：`models.TASKS` / `TASK_ORDER` 增加 `seed`/`gold`/`liaoning`，`worker.MODULES` 增加对应模块；三者不进入 `BATCH_TASKS`，前端用独立的 `batchTaskOrder` 保持一致。
7. **容器打包**：`.dockerignore` 与 `Dockerfile` 增加 `liaoning/`、`fixtures/`、`flow.js`。
8. **回归测试**：新增 `tests/test_integration.py`，并同步原有任务清单断言。

## 未纳入 / 边界

- `cmcc_fee.py` 不进入 Actions：充值页会话约 180 秒有效，必须抓完立刻本地执行。
- 流量 Widget 依赖 macOS launchd 与 iPhone Scriptable/iCloud，只在 Mac 本机运行，不进入 Docker 任务计划。
- `compose.image.yaml` / `compose.fn.yaml` 仍指向上游已发布镜像；整合版需使用 `compose.yaml` 本地构建或自行发布镜像。
- 三个上游均未声明开源许可证，本仓库不替其声明新许可证；原免责声明见 `docs/CLI_UPSTREAM.md` 末尾。
