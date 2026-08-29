# 1 分钟免费部署指南（Google Apps Script + Google Sheets）

> 适合 **GitHub Pages / 纯静态站点**，**零服务器零费用**，永久免费 HTTPS。
> 最终让你的学术主页 https://liuliyuanhzau.github.io/ 显示实时 IP 属地统计。

---

## 🎯 做什么（3 步）

1. 把 `apps-script.gs` 的代码复制到 Google Apps Script
2. 点"Deploy as Web App" → "Anyone"
3. 把返回的 URL 填回 `index.html` → 推到 GitHub → 完成 ✅

---

## 📖 Step 1：创建 Apps Script 项目

1. 用浏览器登录你的 Google 账号（和用来看 YouTube/Gmail 的那个即可）。
2. 打开 <https://script.google.com/>  → 点左侧 `New project`（新建项目）。
3. 把默认的 `Code.gs` 里的内容 **全删掉**。
4. 打开本仓库根目录的 [`apps-script.gs`](./apps-script.gs) → 全选复制 → 粘贴回 Code.gs。
5. 点菜单栏 `File → Rename project`（重命名项目），随便写个名字：`liuliyuanhzau-visit-stats`。

### Step 1.5 第一次授权（必做！）

第一次运行会弹权限窗口。**先跑一下 `testSetup` 函数**完成授权，顺便把数据表建好：

1. 代码上面的函数下拉框 → 选 `testSetup`。
2. 点旁边的 **▶ Run（运行）**。
3. 弹出 `Authorization required（需要授权）` → 点 `Review permissions`。
4. 选择你的 Google 账号 → 出现 **"Google hasn’t verified this app"** 提示 →
   - 不用怕，这是你自己写的代码，安全无风险
   - 点左下角 **`Advanced`（高级）** → 点 **`Go to liuliyuanhzau-visit-stats (unsafe)`**
   - 点 **Allow（允许）** 授权
5. 回到 Sheets 首页 <https://docs.google.com/spreadsheets> 会看到多了一张表：
   > **学术主页访问日志 · liuliyuanhzau.github.io**

如果出现这张表，说明 **授权 + 建表 成功** ✅

---

## 🚀 Step 2：部署为 Web App（拿 URL）

1. 回到 Apps Script 编辑器右上角 → 点 **Deploy → New deployment（新建部署）**。
2. 左上角齿轮图标 ⚙️ → 选 **Web app**。
3. 填写表单：
   - **Description（说明）**：随便写，比如 `v1.0`
   - **Execute as（执行为）**：选 **`Me (你的邮箱)`** ✅
   - **Who has access（谁可以访问）**：**必须**选 **`Anyone`（任何人）** ✅
     > 否则 GitHub Pages 跨域调用会被 Google 拦截（401/403）。因为是公开统计接口，选 Anyone 无风险。
4. 点右下绿色 **Deploy（部署）** 按钮。
5. 再次授权一次（和 Step 1.5 流程一样）。
6. 出现 **"Deployment successfully updated"** → 复制那个 `Web app URL`，长这样：

   ```
   https://script.google.com/macros/s/AKfycbxXXXXXXXXX__你的很长一串ID__XXXXXXXXXXXX/exec
   ```

👉 **先把这个 URL 存到记事本里，后面 Step 3 要用。**

---

## ✏️ Step 3：填回 index.html & 推 GitHub

1. 打开本仓库根目录的 [`index.html`](./index.html) → 搜索关键词 `VISIT_API_BASE`（大约在第 **901 行**）。
2. 你会看到三行被注释掉的 `var VISIT_API_BASE = ...`，**只取消"模式 A"那一行**的注释，并把 URL 填进去：

   ```javascript
   // ① 模式 A（免费 · 推荐）: Google Apps Script Web App
   var VISIT_API_BASE = "https://script.google.com/macros/s/AKfycbxXX你的真实IDXXX/exec";

   // ② 模式 B : 自己服务器运行 server.py
   // var VISIT_API_BASE = "https://stats.your-domain.com";

   // ③ 模式 C : 同源部署（server.py 同时托管 index.html），保持 ""（默认）
   // var VISIT_API_BASE = "";
   ```

3. **保存 index.html**。
4. 提交并推送到 GitHub（替换成你自己的仓库）：

   ```bash
   git add index.html apps-script.gs apps-script-deploy.md
   git commit -m "feat: 接入实时 IP 属地统计（Google Apps Script 免费后端）"
   git push origin main   # 或者 master，看你分支名
   ```

5. 等 GitHub Pages 构建完成（通常 30 秒 ~ 2 分钟） → 刷新
   <https://liuliyuanhzau.github.io/>

---

## 👀 验证：怎么判断"成功了"？

成功的话页面会出现 **"📊 Live Stats"** 板块：

| 看到什么 | 表示什么 |
|---|---|
| 主区卡片显示 **累计访问 / 今日 / 独立 IP** 真实数字，不是 0 | ✅ 后端已连通 |
| 底部提示条显示 **✅ 数据由 Google Sheets 实时提供** | ✅ 连接正常 |
| 底部显示 **🌍 您来自：湖北 · 武汉** + `58.*.*.*` 掩码 IP | ✅ IP 定位正常 |
| 打开 Sheets 那张表，看到你自己的访问记录在追加 | ✅ 写入成功 |

| 没成功时看到什么 | 排查什么 |
|---|---|
| 底部提示条显示 **💡 当前使用本机记录（localStorage）** | 你还没填 `VISIT_API_BASE`，回到 Step 3 |
| 底部提示条显示 **🟡 使用 Google Apps Script 后端 · 请检查 Apps Script 部署权限** | Step 2 里 "Who has access" 没选 Anyone，回去 **Manage deployments → 笔图标 → 改 Anyone → 保存** |
| 一直显示 `—` 或 0，且 Sheets 表是空的 | 先手动刷新你的学术主页 2 次 → 等 10 秒再看；如果还空 → 打开浏览器 DevTools → Console 看报错（99% 是 URL 没填对） |

---

## 🔁 以后想更新代码怎么办？

如果以后改了 `apps-script.gs`（比如加字段 / 改统计逻辑），**不要**New deployment，按下面：

1. Apps Script 右上 → **Deploy → Manage deployments**
2. 点现有部署那一行的 **✏️ 铅笔图标（Edit）**
3. 顶部 **Version** 选 **New version**（新版本）
4. 点 **Deploy（部署）** → 得到同一个 URL（没变！不需要改 index.html）

---

## 📝 存了哪些数据？（隐私友好）

| 列名 | 内容 | 是否可识别个人 |
|---|---|---|
| Time | 访问时间（北京时间） | 否 |
| Date | 日期 YYYY-MM-DD | 否 |
| IP | 掩码 IP（`58.19.12.*`，最后一段永远丢弃） | 否 |
| Country / Region / City | 国家 / 省 / 市（IP 定位） | 否 |
| ISP | 运营商（如 CMCC / Hubei Telecom） | 否 |
| Referer | 从哪个页面点进来的（有就有，没有就空） | 视情况 |
| UA / Lang / Screen / TZ / Page | 浏览器型号、语言、屏幕尺寸、时区、路径 | 否 |

- **不保存完整 IP**，不可反查到任何具体个人。
- 数据保存在**你自己 Google 账号下的 Sheets**，Google 不外泄。
- 不使用任何分析埋点 SDK，代码全透明（就是仓库里的 `apps-script.gs`）。

---

## ⏱ 常见故障 & 修复

| 报错 / 现象 | 修复 |
|---|---|
| Apps Script 返回 **401 Unauthorized** 或 **403 Forbidden** | 重新部署 → Who has access 选 **Anyone** → **New version** Deploy |
| 控制台出现 **CORS 错误** / **MIME type text/html is not executable** | 同上；确认 Execute as = Me；URL 最后必须是 `/exec`，不是 `/dev` |
| 控制台出现 **"Backend HTTP 302"** 或 **Redirect** | 正常，Apps Script 本来就是 302，`fetch` 里已经配置 `redirect:'follow'`；如果真的失败了检查地址拼写 |
| Sheets 里追加行但是数字一直 0 | 通常是时区问题；代码已固定 `Asia/Shanghai`，国内不用改；海外用户可在 Apps Script 项目设置 → Time zone 改 `GMT+08:00` |
| 想重置数据从头统计 | 直接清空那张 Sheets 表里的数据（保留表头行！），然后刷新主页；缓存 60 秒后清零 |
| 想换 IP 定位接口 | 定位是前端用 `ipwho.is + ipapi.co` 做完再发给后端，Apps Script 无需改 |

---

祝你论文顺利 🎉 —— liuliyuanhzau 学术主页 · 实时访问统计
