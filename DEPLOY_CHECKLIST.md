# 🚀 3 分钟部署完成清单（推荐打印对照）

> 所有文件都准备好了：`index.html` / `apps-script.gs` / `apps-script-deploy.md` / `push-and-deploy.sh` / 本文件
> 你只需要 **跑 1 条脚本 + 在网页上点 ~10 下按钮** 即可

---

## ⏱ 进度总览

| 步骤 | 内容 | 耗时 | 你需要做什么 | 状态 ⬜ |
|---|---|---|---|---|
| **①** | push 到 GitHub Pages → 立刻看到 Live Stats（本机模式） | 30 秒 | 运行 1 条命令 | ⬜ |
| **②** | 创建 + 部署 Google Apps Script → 拿到 `/exec` URL | ≈ 2 分钟 | 复制粘贴 + 点按钮 | ⬜ |
| **③** | 把 URL 写回 index.html 再 push 一次 | 10 秒 | 粘贴 URL + 回车 | ⬜ |
| **④** | 线上确认 "✅ 数据由 Google Sheets 实时提供" | 30 秒 | 刷新学术主页 → 对照终验表 | ⬜ |

---

## 🟢 Step ①：1 条命令 → Live Stats 立刻上线（30 秒）

```bash
# 在你本地 liuliyuanhzau.github.io 仓库根目录执行：
#   · 如果你已经把 5 个文件拷进去了
bash push-and-deploy.sh
```

脚本会自动帮你：
- ✅ 检查 5 个文件齐全 / 当前确实在正确仓库里
- ✅ commit `index.html + apps-script.gs + apps-script-deploy.md + DEPLOY_CHECKLIST.md + push-and-deploy.sh`
- ✅ `git push origin HEAD:main`
- ✅ 结束后屏幕上打印 Step ② 要粘贴的 `apps-script.gs` 完整内容（不用自己再去开文件）
- ✅ 等你第 ⑦ 步粘贴完 Web App URL → 自动 sed 替换 → 再 push 一次

**执行完立刻验证**（另开终端）：
```bash
# 等 GitHub Pages 构建 ≈60 秒后
curl -sS https://liuliyuanhzau.github.io/ | grep -o '📊 Live Stats' | head -1
# 预期输出：📊 Live Stats    ← 表示板块已经在页面上了
```

---

## 🟡 Step ②：创建 + 部署 Apps Script（≈2 分钟）

全程在**浏览器**里完成，必须是**能访问 Google**的浏览器。
下面每一步的标题，你点击后对应跳转到要打开的网址。

### 2.1 打开 Apps Script 首页

👉 **<https://script.google.com/home>**

登录 Google 账号 → 你会看到顶部有 "New project（新建项目）" 蓝色按钮。
> 如果有欢迎引导，直接关掉。

### 2.2 新建项目

- 点左上角 **「➕ New project（新建项目）」**
- 大约 3~5 秒打开代码编辑器（左边是文件树，中间是 Code.gs 编辑区）

### 2.3 粘贴代码（关键 🔑）

屏幕上现在展示的是一个默认的 `function myFunction(){}` 的模板，**做下面 3 个动作**：

1. 左侧文件树里点 **Code.gs** → 进入编辑页
2. 键盘按 **`Ctrl + A`**（Mac 是 `⌘A`）全选所有文字
3. **按 Delete 键删除**
4. 打开你本地仓库里的 **`apps-script.gs`**（或看 `push-and-deploy.sh` 运行时屏幕上 `COPY START` 和 `COPY END` 之间的内容），**Ctrl+A 全选 → Ctrl+C 复制 → Ctrl+V 粘贴到 Apps Script 编辑器**

确认编辑器里最上面一行是：
> `/* ============================================================ `  
> ` *  📚 学术主页访问统计 · Google Apps Script 后端 (零服务器)`

如果对得上，就是粘贴正确了 ✅

### 2.4 改项目名（可选，推荐）

顶部菜单 **File → Rename project** → 输入 `liuliyuan-stats` → Rename

### 2.5 第一次授权（★）

> 这是整个流程里**唯一看起来复杂**的一步，但其实只有 6 次点击。截图我无法直接上传，下面用文字精准对应每一步的按钮位置和文字：

1. 编辑器顶部正中间有个**函数下拉框**（默认显示 `myFunction`，如果没有就在 ▶️ Run 按钮左边）
   - 点下拉框 → 选 **`testSetup`**
2. 下拉框左边那个 **▶️ Run 按钮** → 点它
3. 立刻弹一个小弹窗 **"Authorization required（需要授权）"**
   - 点击里面的 **`Review permissions（查看权限）`** 按钮
4. 弹出 Google "选择账号" 窗口 → **选你刚才登录的那个 Google 账号**
5. **关键：**会出现 "**Google hasn’t verified this app（此应用未经 Google 验证）**" 警告页面
   - 这是正常的 —— 代码是你自己写的，没有上传到 Google 应用商店，所以必然没被 Google 官方"验证"
   - 页面**左下角**有一个小字按钮 **`Advanced（高级）`** → 点它
   - 底部会多出一行小字 **`Go to liuliyuan-stats (unsafe)`**（或项目名 whatever）→ 点它
   - 进到权限表 → 勾选 **`See, edit, create, and delete all your Google Sheets spreadsheets` 等 2 项**（其实会默认全选）→ 点底部绿色 **`Allow（允许）`**
6. 回到代码编辑器，下面的 **Execution log** 会刷出：
   ```
   [时间] Spreadsheet: https://docs.google.com/spreadsheets/d/xxxx
   [时间] Sheet: 访问日志, rows = 0
   Execution completed
   ```
   你也可以打开 <https://docs.google.com/spreadsheets/u/0/> 确认多了一张表：
   > **学术主页访问日志 · liuliyuanhzau.github.io**

**授权失败怎么办？**
- 如果没看到 "Advanced"，试试**换一个 Google 账号**（公司/学校邮箱有时策略受限）
- 仍不行？直接看 `apps-script-deploy.md` 里的「常见故障 & 修复」表

### 2.6 部署为 Web App（★★★）

这是你拿到最终 `/exec` URL 的那一步：

1. 代码编辑器**右上角** → 点 **`Deploy（部署）`** → 选择 `New deployment（新建部署）`
2. 弹出 "New deployment" 模态框：
   - 左上角有一个 ⚙️ 齿轮图标（**Select type** 右边）→ 点它 → 选 **`Web app`**
   - **Description（说明）**：填 `v1.0`（随便写）
   - **Execute as（执行为）**：选 **`Me (<你的邮箱>)`** ✅ 必须是它
   - **Who has access（谁可以访问）**：**必须选 `Anyone（任何人）`** ✅ ✅ ✅
     > ❌ 千万不要选 "Anyone with Google account" 或 "Only myself"，否则 GitHub Pages 跨域调用会被 Google 拦成 401/403！
3. 点右下角绿色 **`Deploy（部署）`** 按钮
4. 又弹一次授权流程（和 2.5 一模一样，**再按同样步骤 Allow 一次**）
5. 弹 **Deployment successfully updated** 小框
   - 复制那个长这样的 **`Web app URL`**：
     ```
     https://script.google.com/macros/s/AKfycbx__________________XXX_____________________/exec
     ```
   - 这就是你要的最终 URL！**先保存到记事本里**，后面 Step ③ 要用到。

---

## 🔵 Step ③：把 URL 写回 index.html → 再 push 一次（10 秒）

如果你是用 `push-and-deploy.sh` 跑的：
- Step ② 做到一半脚本已经在问你 "把 Web app URL 粘贴到这里：" 了 → **直接粘贴 + 回车**
- 脚本会自动 sed 替换 → 自动 `git add / commit / push`
- 结束 🎉

如果你是手动操作的：
```bash
# 在本地 liuliyuanhzau.github.io 仓库根目录执行
# （下面一行里的 URL 替换成你自己的 /exec URL）
URL="https://script.google.com/macros/s/AKfycb_______你的__________ID_______/exec"
sed -i "s|// var VISIT_API_BASE = \"https://script.google.com/macros/s/AKfycb______________REPLACE_ME__________/exec\";|var VISIT_API_BASE = \"$URL\";   // 模式 A · Google Apps Script|" index.html
git add index.html
git commit -m "config: 接入 Google Apps Script 后端 URL"
git push origin main
```

---

## 🎯 Step ④：终验清单（全部打勾才算部署完成）

等 GitHub Pages 构建 **60–120 秒** → 刷新 **<https://liuliyuanhzau.github.io/>**

### A. 浏览器可见层

| 检查项 | 通过标准 | ⬜ |
|---|---|---|
| 1. Live Stats 板块可见 | Publications 上一行有「📊 Live Stats LIVE」大标题 | ⬜ |
| 2. 三张数字卡都不是 0 | 累计访问 / 今日访问 / 独立访客 都 ≥ 1（你刷新 2 次就有值了）| ⬜ |
| 3. Top 榜至少有 1 条数据 | 看到 "China · Hubei · Wuhan" 类似条目 + 数字≥1 | ⬜ |
| 4. 7 天趋势图今天那一列有高度 | "08-XX 今天" 那一条柱子非 0 | ⬜ |
| 5. 底部提示条✅绿色模式 | 显示 **「✅ 数据由 Google Sheets 实时提供 · 每 15s 自动刷新」** | ⬜ |
| 6. "您来自" 正确显示 | 比如 "🌍 您来自：China · Hubei · Wuhan `58.19.12.*`" | ⬜ |
| 7. 侧栏小统计同步 | 左侧目录下也有小的「📊 Visit Statistics」和 3 个数字 | ⬜ |

### B. 网络层（打开 DevTools → Network，过滤 Fetch/XHR）

| 检查项 | 通过标准 | ⬜ |
|---|---|---|
| 8. POST OK | 有一条请求：`script.google.com/macros/s/xxx/exec?action=visit` 状态码 302 → 再 200，响应 JSON 里 `ok:true` | ⬜ |
| 9. GET OK | 每 15 秒来一条 `GET .../exec?action=stats` 响应 `stats.totalVisits` ≥ 1 | ⬜ |
| 10. 没有 401/403 | 任何一条请求都不能是 401/403，否则回 Step 2.6 检查 Who has access=Anyone | ⬜ |

### C. 数据层（打开 Sheets 那张表）

| 检查项 | 通过标准 | ⬜ |
|---|---|---|
| 11. 有访问日志 | `学术主页访问日志 · liuliyuanhzau.github.io` → Sheet「访问日志」里行数 ≥ 2（含表头）| ⬜ |
| 12. IP 全部打码 | C 列「IP(打码)」格式全是 `X.X.X.*`，没有完整 IP | ⬜ |
| 13. 属地名正确 | N 列「完整属地名」包含 China、Hubei、Wuhan 之类（你自己打开页面时的位置）| ⬜ |

### ❌ 如果没通过？

99% 的情况是下面 3 类问题之一：

| 症状 | 大概率原因 | 怎么修 |
|---|---|---|
| 页面上根本看不到 Live Stats 板块 | Step ① 没 push 成功 | 回到 ① 再 `git status` 检查 `index.html` 是否真的在 main 分支里；打开 raw.githubusercontent.com 看文件内容 |
| 底部提示显示 "💡 当前使用本机记录（localStorage）" | Step ③ 没写入 / 格式写错了 | grep `VISIT_API_BASE = "https://script.google.com/macros/s/AKfycb` index.html 必须有结果（且没有 `//` 在开头）|
| 提示 "🟡 使用 Google Apps Script 后端 · 请检查部署权限" | Step 2.6 Who has access 不是 Anyone | Apps Script → Deploy → Manage deployments → ✏️ Edit → 改 Anyone → Save → New version Deploy |
| 控制台 401 / 403 | 同上 | 同上 |
| 控制台 CORS 报错 | 同上 + Execute as 不是 Me | 检查两个设置项 |
| IP 定位结果是空 / "查询中…" | 免费接口 ipwho.is 被本地网络拦截了 | 刷新 1–2 次（会自动降级到 ipapi.co）；或者开无痕窗口试 |

---

祝你顺利！🎉 有问题看 `apps-script-deploy.md` 的「常见故障 & 修复」表。
