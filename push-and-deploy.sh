#!/usr/bin/env bash
# ========================================================================
#  学术主页 "一键 push + 部署助手" 脚本
# ========================================================================
#  用法：
#    1) 你在自己电脑（或有 git 凭据 + 能访问 Google 的浏览器）上，把 /workspace
#       里这 5 个文件拷到你本地 liuliyuanhzau.github.io 仓库根目录，覆盖旧的：
#         index.html  apps-script.gs  apps-script-deploy.md
#         push-and-deploy.sh（本文件） DEPLOY_CHECKLIST.md
#
#    2) 在本地仓库根目录执行：
#         bash push-and-deploy.sh
#
#    3) 脚本会自动：
#         · commit 并 push 3 个文件到 origin/main（Live Stats 立刻上线）
#         · 在屏幕上打印 3 段 "复制 -> 粘贴 -> 点按钮" 的步骤文案
#         · 完成 Apps Script 部署后，把拿到的 Web App URL 贴回 index.html
#           再自动 commit & push 第 2 次（后端连通）
# ========================================================================
set -euo pipefail

RED=$'\033[1;31m'; GREEN=$'\033[1;32m'; YELLOW=$'\033[1;33m'; CYAN=$'\033[1;36m'; BOLD=$'\033[1m'; RESET=$'\033[0m'

# ---------------- 依赖检查 ----------------
need() { command -v "$1" >/dev/null 2>&1 || { echo "${RED}缺少依赖：$1 请先安装${RESET}"; exit 1; }; }
need git
need curl

# ---------------- 仓库检查 ----------------
if [[ ! -f index.html || ! -f apps-script.gs || ! -f apps-script-deploy.md ]]; then
  echo "${RED}❌ 当前目录缺少 3 个必需文件：index.html / apps-script.gs / apps-script-deploy.md"
  echo "   请先把 /workspace 里这 5 个文件拷到你本地 liuliyuanhzau.github.io 仓库根目录。${RESET}"
  exit 1
fi
if ! git rev-parse --git-dir >/dev/null 2>&1; then
  echo "${RED}❌ 当前目录不是 git 仓库，请进入 liuliyuanhzau.github.io 仓库根目录再执行。${RESET}"
  exit 1
fi
REMOTE=$(git remote get-url origin 2>/dev/null || true)
if [[ "$REMOTE" != *"liuliyuanhzau/liuliyuanhzau.github.io"* ]]; then
  echo "${YELLOW}⚠️  当前 origin=$REMOTE，不是 liuliyuanhzau/liuliyuanhzau.github.io？"
  read -r -p "   继续吗？[y/N] " ok
  if [[ "$ok" != "y" && "$ok" != "Y" ]]; then exit 1; fi
fi

# ==============================================================
#  🟢 第 1 步：push Live Stats 到 GitHub Pages
# ==============================================================
echo ""
echo "${BOLD}${CYAN}══════════════════════════════════════════════════════${RESET}"
echo "${BOLD}${CYAN} Step 1 / 3　推送 Live Stats 到 GitHub Pages${RESET}"
echo "${BOLD}${CYAN}══════════════════════════════════════════════════════${RESET}"

git config user.name  "Liyuan Liu" 2>/dev/null || true
git config user.email "liuliyuanhzau@users.noreply.github.com" 2>/dev/null || true

BRANCH=$(git branch --show-current)
if git status -s | grep -q .; then
  git add index.html apps-script.gs apps-script-deploy.md push-and-deploy.sh DEPLOY_CHECKLIST.md 2>/dev/null || true
  git add index.html apps-script.gs apps-script-deploy.md
  git commit -m "feat: 接入实时 IP 属地统计（Live Stats）

- 主板块（累计/今日/独立/Top榜/7天趋势）+ 侧栏精简版
- IP 定位（ipwho.is + ipapi.co），掩码入库
- 15s 实时刷新，localStorage 无后端兜底
- 附带 Google Apps Script 后端（apps-script.gs）和部署手册"
fi

echo ""
echo "${GREEN}▶️  推送到 origin/$BRANCH …${RESET}"
if git push origin HEAD:main; then
  echo "${GREEN}✅ Step 1 完成 —— 30 秒 ~ 2 分钟后："
  echo "   打开 https://liuliyuanhzau.github.io/ 就能看到『📊 Live Stats』板块${RESET}"
else
  echo "${YELLOW}⚠️  push 失败（可能你当前分支不是 main 或需要先 pull rebase）。"
  echo "   请手动：git push origin <你的分支>:main${RESET}"
fi

# ==============================================================
#  🟡 第 2 步：部署 Google Apps Script（需要你在浏览器点）
# ==============================================================
echo ""
echo "${BOLD}${CYAN}══════════════════════════════════════════════════════${RESET}"
echo "${BOLD}${CYAN} Step 2 / 3　部署 Apps Script 后端${RESET}"
echo "${BOLD}${CYAN}══════════════════════════════════════════════════════${RESET}"
echo ""
echo "  (必须在你能访问 Google 的浏览器里操作，大约 2 分钟)"
echo ""
cat <<'STEPS'
① 打开 👉 https://script.google.com/home  登录 Google 账号
② 左上角 「New project（新建项目）」→ 等编辑器打开
③ 左侧点击「Code.gs」→ Ctrl+A 全选 → 删除 → 在下面 "--- COPY START ---"
   和 "--- COPY END ---" 之间的全部代码复制粘贴进去
④ 顶部函数下拉框选 "testSetup" → 点左边 ▶️ Run
   → 第一次弹 "需要授权"：
     · Review permissions → 选你的账号
     · → "Google hasn't verified this app"：
       点左下角 Advanced → Go to xxx (unsafe) → Allow
⑤ 左上角项目改名（File → Rename project）：随便写 "liuliyuan-stats"
⑥ 右上角 Deploy → New deployment
   · ⚙️ → Web app
   · Description: v1.0
   · Execute as: Me  <-- 必须是 Me
   · Who has access: Anyone  <-- 必须是 Anyone
   · Deploy → 再授权一次 → 完成
⑦ 成功后复制 "Web app URL"（格式 https://script.google.com/macros/s/XXX/exec）
   👉 粘贴回下面脚本询问你的位置即可

==================== COPY START (apps-script.gs) ====================
STEPS
cat apps-script.gs
echo "==================== COPY END  (apps-script.gs) ===================="
echo ""

while true; do
  read -r -p "${YELLOW}✅ 第 ⑦ 步完成了吗？把 Web app URL 粘贴到这里： ${RESET}" URL
  if [[ -z "$URL" ]]; then
    echo "  还没填哦（示例：https://script.google.com/macros/s/AKfycbxxx.../exec）"; continue
  fi
  if [[ ! "$URL" =~ ^https://script\.google\.com/macros/s/[^/]+/exec$ ]]; then
    echo "${RED}  格式不对。必须是 https://script.google.com/macros/s/<一串ID>/exec${RESET}"; continue
  fi
  break
done

# ==============================================================
#  🔵 第 3 步：把 URL 写回 index.html → 再 push 一次
# ==============================================================
echo ""
echo "${BOLD}${CYAN}══════════════════════════════════════════════════════${RESET}"
echo "${BOLD}${CYAN} Step 3 / 3　写回 URL 并再次 push${RESET}"
echo "${BOLD}${CYAN}══════════════════════════════════════════════════════${RESET}"

# 用 sed 替换 index.html 第 901 行附近的 "模式 A"：
#   取消注释 + 替换占位 URL
PAT_LINE='\/\/ var VISIT_API_BASE = "https://script.google.com/macros/s/AKfycb______________REPLACE_ME__________\/exec";'

if grep -q "$PAT_LINE" index.html; then
  NEW_LINE="var VISIT_API_BASE = \"$URL\";   // 模式 A · Google Apps Script（免费·推荐）"
  if [[ "$OSTYPE" == "darwin"* ]]; then
    # macOS sed
    sed -i '' "s|$PAT_LINE|$NEW_LINE|" index.html
  else
    sed -i "s|$PAT_LINE|$NEW_LINE|" index.html
  fi
  echo "${GREEN}✅ 已把 VISIT_API_BASE 写入 index.html${RESET}"
else
  echo "${YELLOW}⚠️  没找到注释中的占位行（可能你之前手动改过）。"
  echo "   回退方案：用任意文本编辑器打开 index.html，定位到"
  echo "   『// var VISIT_API_BASE = "https://script.google.com/macros/s/AKfycb___REPLACE_ME___/exec";』"
  echo "   取消注释，把里面的 URL 替换为：$URL${RESET}"
  read -r -p "   已手动替换好了？ [y/N] " ok
  if [[ "$ok" != "y" && "$ok" != "Y" ]]; then exit 1; fi
fi

echo ""
echo "${GREEN}▶️  再次 push 后端地址到 origin/main …${RESET}"
git add index.html
git commit -m "config: 接入 Google Apps Script 后端地址

VISIT_API_BASE = $URL"
git push origin HEAD:main

echo ""
echo "🎉 ${BOLD}${GREEN}全部部署完成！${RESET}"
echo ""
echo " 请等待 30–60 秒 GitHub Pages 构建 → 刷新："
echo "    👉 https://liuliyuanhzau.github.io/"
echo ""
echo " 验证成功标志："
echo "    ✅ 底部提示条显示『✅ 数据由 Google Sheets 实时提供』"
echo "    ✅ 累计/今日/独立 IP 数字不是 0（刷新 2 次就会 ≥1）"
echo "    ✅ 打开 Google Sheets『学术主页访问日志』，看到新增访问记录"
