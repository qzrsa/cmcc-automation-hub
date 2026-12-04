# 会话现签与风控要点

摘自 mli84 上游实测结论，完整加密字段与抓包截图见 [CLI_UPSTREAM.md](CLI_UPSTREAM.md)。

## 为什么不需要保活

`appTokenLogin` 校验 JSESSIONID 会话，闲置约 1~3.5 小时即被回收；而冷启动的
`client.app.coc.10086.cn` → `POST /biz-orange/LN/uamonekeylogin/autoLogin` **不校验会话**，
靠请求体里 RSA 加密的 `cellNum` 识别用户。因此每次运行现签一张新会话即可，无需常驻进程。

登录失败时 `cmcc_sign.exchange_session()` 自动调用 `cmcc_session.mint_cookie()` 现签并重试一次。
模板来自 HAR（ `--har` ）或环境变量 `CMCC_SESSION_TEMPLATE`。

## 限频与静默

- 现签结果落盘 `.cmcc_mint_<尾号>.json`，跨进程复用 8 小时；
- 两次现签至少间隔 10 分钟；
- 命中 `233031` / `214100` / `214103` / `213245` 后分别静默 10 分钟 / 2 小时 / 24 小时 / 2 小时；
- 静默期内所有脚本跳过登录，继续重试只会延长封控；
- 已被风控时删除缓存无效，需在 App 内完成人脸识别并暂停定时任务至少一天。

`213245`（「该手机号码登录已过期」）不是风控，而是模板里的 `t`（一键登录票据）约 30 天到期，
或 App 内重新登录使其作废。此时必须重抓 `uamonekeylogin` 并 `--har` 重新导入模板。

## 加密链路

| 项 | 算法 |
| --- | --- |
| 请求体 | AES-128-CBC(`tVkdaRWRY0ZkV1Vr` / `VjFSQ1ZtVkQxRTlQ`) + PKCS7 → base64 |
| 响应体 | base64 → AES-128-CBC(`RYV0hCV1lV25KYVJ` / `VjFSQ1ZtVkQxRTlQ`) |
| `x-token` | base64(AES-CBC(`bAIgvwAuA4tbDr9d` / `9791027341711819`)(`xk_path_x-time_x-nonce`)) |
| `xs` | md5(url + `_` + 明文 JSON + `_Leadeon/SecurityOrganization`) |
| `x-sign` | md5(x-token + `_` + x-time + `_` + x-nonce + `_` + 当前 JSESSIONID) |

网关强校验 `x-qen` / `xs` / `xk` / `cv`；`Cookie` 头必须存在（值可随意）。该域名需要
`OP_LEGACY_SERVER_CONNECT`，只设 `SECLEVEL=1` 会握手失败。

## 常用命令

```bash
python cmcc_session.py --har capture.har        # 提取模板 / profile
python cmcc_session.py --print-template         # 供 Actions Secret 使用
python cmcc_session.py --refresh                # 手动现签（调试）
python cmcc_session.py --show                   # 查看会话有效期
python cmcc_session.py --self-test              # 离线自检
```
