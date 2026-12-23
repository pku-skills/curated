---
name: qoder-quota-apply
description: 查询北京大学 Qoder 剩余 credits，并在额度不足时通过校内门户申请增加额度。当用户提到"Qoder 额度不够/用完了""查 Qoder 剩余 credits""申请 Qoder 额度"，或需要排查 Qoder 额度申请为什么被自动中止时使用。
---

# Qoder 额度查询与申请

北大在校师生开通 Qoder 后，当月 Credit 额度耗尽时，可在校内门户申请增加额度：每次通过后 +2000 Credit，当月有效。

依赖 [agent-browser](https://github.com/vercel-labs/agent-browser) 和 [agsecret](https://github.com/agyard/agsecret)，未安装时先安装。

## 准备

把 IAAA 账号存进 agsecret，凭据名自定（下称 `<CRED>`）：

- 学号：存为 `plain`
- 密码：存为 `password`
- 动态口令（若学校要求）：存为 `totp`

密码和动态口令只通过 `agsecret exec -- agent-browser fill @<ref> <ID>` 注入，不要写进命令行或脚本。

全程使用同一个 agent-browser session，避免反复登录。

## 查剩余 credits

1. 打开 `https://aliyun.pku.edu.cn`，会跳到 IAAA 登录页。
2. `snapshot -i` 找到学号框、密码框和 Login 按钮：填学号，用 agsecret 注入密码，点 Login；出现 OTP 输入框时注入动态口令后再点 Login。
3. 登录后点「使用 Qoder」，经 SAML 跳到 `qoder.com.cn`。
4. 打开 `https://qoder.com.cn/account/usage`。
5. 在该页面用 `agent-browser eval` 发两个同源请求（带 cookie）读数：
   - `/api/v2/me/usages/big_model_credits` → `total_quota.quota_summary`：个人席位当月配额
   - `/api/v1/me/organization-shared-usages/big_model_credits` → `shared_quota.quota_summary`：我在组织资源包中的份额
   - **剩余可用 credits = 两者 `remaining_value` 之和**

如果给 agent-browser 配了 `--allowed-domains` 白名单，必须包含 `qoder.com.cn` 和 `*.alicdn.com`，否则 `/account` 页面会是空白。

## 申请增加额度

只在剩余 credits **低于 1000** 时申请，原因见下一节。

1. 打开 `https://portal.pku.edu.cn/portal2017/`，未登录会跳 IAAA，按上面的方式登录。
2. 在顶部搜索框输入「Qoder额度申请」并回车，点第一条结果（新标签页），进入办事大厅的事项页面。
3. 点「立即申请」进入表单：姓名和学工号自动带出，只有必填的「申请事由」。
4. 若弹出「继续填写 / 重新开始」（之前填过、留有草稿），点「继续填写」。
5. 填好申请事由，点「立即提交」→ 弹出「请选择下一个节点审批人」（默认已勾选）→ 点「确认」。
6. 提交成功后会跳到 `process.pku.edu.cn` 的「我的申请」。

## 审批规则

- 审批由机器自动完成，几秒内出结果。
- **只有剩余 credits 低于 1000 才会通过**；≥1000 时提交会被直接中止，审批意见为「目前您的剩余额度超过1000 credit，可在低于1000 credit后再申请增加额度」。
- 每次通过 +2000 Credit，加在资源包额度上（limit +2000），当月有效。
- 不要为了"提前申请"而在 ≥1000 时提交，只会留下一条已中止记录。

## 确认结果

- 在「我的申请」看状态：**已完成** = 通过；**已中止** = 被拒，看审批意见。
- 或重新读上面两个接口，确认资源包 `limit_value` 已 +2000。

## 常见问题

- IAAA 登录页找不到学号/密码框：可能出现了验证码、账号被锁或换了二次验证方式，需要人工处理。
- 表单按钮或弹窗文案变了：重新 `snapshot -i` 确认元素后再点。
- 门户或办事大厅会话过期会跳回 IAAA，重新登录即可。
