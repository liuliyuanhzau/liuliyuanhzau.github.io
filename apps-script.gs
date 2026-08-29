/* ============================================================
 *  📚 学术主页访问统计 · Google Apps Script 后端 (零服务器)
 * ============================================================
 *  工作方式：
 *   - 把本文件代码粘贴到 script.google.com 新建的「Apps Script 项目」里
 *   - 第一次运行时会自动在你的 Google Drive 创建一张表格
 *     （默认名："学术主页访问日志 · liuliyuanhzau.github.io"）
 *   - 点击右上角「部署 → 新建部署」→ 类型选「Web 应用」
 *     · Execute as: Me
 *     · Who has access: Anyone（这样访客匿名访问也能写入）
 *   - 复制「Web 应用 URL」粘贴到 index.html 第 893 行 VISIT_API_BASE
 *
 *  提供两个 HTTP 路由（URL 的 ?action= 参数选择）：
 *    POST /?action=visit  →  写入一行访问记录 + 返回 {visitor, stats}
 *    GET  /?action=stats  →  只返回聚合统计 {stats}
 *    GET  /               →  健康检查（浏览器直接打网址可看到 "OK"）
 *
 *  安全 & 配额：
 *   · Apps Script 免费版：90 分钟 / 天 CPU，个人学术主页（日 UV < 5000）完全用不完
 *   · 表格默认共享：只有你（脚本所有者）能看到 & 编辑
 *   · IP 在写入前自动打码（IPv4 末段替换为 *），仅保留属地信息
 * ==========================================================*/

/* ---------- 常量（按需修改） ---------- */
var SHEET_NAME   = "访问日志";                   // 表格里的 Sheet 名（不要改）
var SPREADSHEET_NAME = "学术主页访问日志 · liuliyuanhzau.github.io";
// 列顺序，与写入数组严格对应（如果改顺序，必须同步改 buildRow / 列索引）
var COLUMNS = [
  "时间(Asia/Shanghai)",   // A
  "日期",                  // B
  "IP(打码)",              // C
  "国家",                  // D
  "省份/州",               // E
  "城市",                  // F
  "组织/ISP",              // G
  "浏览器UA",              // H
  "来源页(referer)",       // I
  "语言(lang)",            // J
  "时区(tz)",              // K
  "屏幕分辨率",            // L
  "页面路径",              // M
  "完整属地名(Top榜用)",    // N
];
// 读这些列构建 Top 榜/去重等统计时的 index（0-based）
var COL = { DATE:1, MASKED_IP:2, COUNTRY:3, REGION:4, CITY:5, ORG:6, LOCATION:13 };

// 缓存：避免每次读整张表 + 全量扫描，缓存 30s（足够应对 UV < 10/s）
var CACHE_KEY_STATS   = "visit_stats_v1";
var CACHE_TTL_SEC     = 30;

/* ============================================================
 *  Entry：HTTP 入口（GET/POST 统一经 doGet/doPost）
 * ==========================================================*/
function doGet(e) {
  var action = (e && e.parameter && e.parameter.action) || "";
  if (action === "stats") return json(getStats_());

  // 健康检查
  var sh = getOrCreateSheet_();
  var n = sh.getLastRow() - 1;  // 扣 header
  var body = "OK 👋 Visit Tracker (Apps Script backend)\n"
    + "Spreadsheet: " + sh.getParent().getName() + "\n"
    + "Sheet: " + SHEET_NAME + "\n"
    + "Rows (不含表头): " + Math.max(0, n) + "\n"
    + "Generated: " + new Date().toLocaleString("zh-CN", { timeZone: "Asia/Shanghai" }) + "\n";
  return plain_(body);
}

function doPost(e) {
  if (!e || !e.parameter || e.parameter.action !== "visit") {
    return json({ ok: false, error: "Unknown POST endpoint. Use ?action=visit" }, 400);
  }
  try {
    var payload;
    try {
      payload = JSON.parse(e.postData.contents || "{}");
    } catch (err) {
      payload = {};
    }
    var geo    = payload.geo    || {};
    var client = payload.client || {};

    // 防御：至少有 IP 或 任一 geo 字段（避免空 body 也写一行空的）
    var hasAnyGeo = !!(geo.ip || geo.country || geo.region || geo.city || geo.org);
    if (!hasAnyGeo) {
      return json({ ok: false, error: "Missing geo fields in payload" }, 400);
    }

    // 真正的客户端公网 IP：Apps Script 无法从请求中取出访客 IP
    // （这是 Apps Script 有意为之的安全机制）。所以依赖前端 ipwho.is 返回的 IP。
    // 做打码后再存入（隐私友好）
    var rawIp   = geo.ip || "";
    var masked  = maskIp_(rawIp);
    var country = geo.country || "";
    var region  = geo.region  || "";
    var city    = geo.city    || "";
    var org     = geo.org     || "";
    var locName = buildLoc_(country, region, city, org);

    // 时间（北京时间）
    var now  = new Date();
    var timeStr = Utilities.formatDate(now, "Asia/Shanghai", "yyyy-MM-dd HH:mm:ss");
    var dateStr = Utilities.formatDate(now, "Asia/Shanghai", "yyyy-MM-dd");

    // 写行（有锁，避免并发写入丢行）
    var lock = LockService.getScriptLock();
    try {
      lock.waitLock(8000);
      var sh = getOrCreateSheet_();
      sh.appendRow([
        timeStr,                 // A
        dateStr,                 // B
        masked,                  // C
        country,                 // D
        region,                  // E
        city,                    // F
        org,                     // G
        truncate_(client.ua || ""  , 400),
        truncate_(client.referer || "", 400),
        client.lang   || "",
        client.tz     || "",
        client.screen || "",
        client.page   || "",
        locName,                 // N
      ]);
      // 写入后立刻失效缓存
      try { CacheService.getScriptCache().remove(CACHE_KEY_STATS); } catch (_) {}
    } finally {
      try { lock.releaseLock(); } catch (_) {}
    }

    return json({
      ok: true,
      visitor: {
        ip: masked,        // 返回打码的（前端只展示打码）
        country: country,
        region: region,
        city: city,
        org: org,
      },
      stats: computeStats_(),
    });
  } catch (e) {
    console.error("doPost error: " + e.message);
    return json({ ok: false, error: String(e.message || e) }, 500);
  }
}

/* ============================================================
 *  统计聚合（读整张表 + 内存聚合，30s 缓存）
 * ==========================================================*/
function getStats_() {
  try {
    var cached = CacheService.getScriptCache().get(CACHE_KEY_STATS);
    if (cached) return { ok: true, stats: JSON.parse(cached) };
  } catch (_) {}
  var stats = computeStats_();
  try {
    CacheService.getScriptCache().put(CACHE_KEY_STATS, JSON.stringify(stats), CACHE_TTL_SEC);
  } catch (_) {}
  return { ok: true, stats: stats };
}

function computeStats_() {
  var sh = getOrCreateSheet_();
  var lastRow = sh.getLastRow();
  var today = Utilities.formatDate(new Date(), "Asia/Shanghai", "yyyy-MM-dd");
  if (lastRow <= 1) {  // 只有表头
    return emptyStats_(today);
  }
  // 全量数据（A..N 列，从第 2 行到 lastRow）
  var rows = sh.getRange(2, 1, lastRow - 1, COLUMNS.length).getValues();

  var totalVisits = rows.length;
  var todayVisits = 0;
  var ipSet = {};
  var locCounter = {};
  var countryCounter = {};
  // 近 7 天桶 (今天 - 6 ~ 今天)
  var base = new Date();
  var last7 = [];
  for (var i = 6; i >= 0; i--) {
    var d = new Date(base.getTime() - i * 86400000);
    var dStr = Utilities.formatDate(d, "Asia/Shanghai", "yyyy-MM-dd");
    last7.push({ date: dStr, count: 0 });
  }
  var todayBucketStr = last7[6].date;

  for (var i = 0; i < rows.length; i++) {
    var r = rows[i];
    var date = r[COL.DATE];
    if (date === today) todayVisits++;
    var mip = r[COL.MASKED_IP];
    if (mip) ipSet[mip] = true;
    var loc = r[COL.LOCATION] || "";
    if (!loc) loc = buildLoc_(r[COL.COUNTRY], r[COL.REGION], r[COL.CITY], r[COL.ORG]);
    if (loc) locCounter[loc] = (locCounter[loc] || 0) + 1;
    if (r[COL.COUNTRY]) countryCounter[r[COL.COUNTRY]] = (countryCounter[r[COL.COUNTRY]] || 0) + 1;
    // 近 7 天命中
    for (var j = 0; j < last7.length; j++) {
      if (last7[j].date === date) { last7[j].count++; break; }
    }
  }

  var topLocations = keysByCount_(locCounter, 10);
  var topCountries = keysByCount_(countryCounter, 10);
  var uniqueIPs = Object.keys(ipSet).length;
  var generatedAt = Utilities.formatDate(new Date(), "Asia/Shanghai", "yyyy-MM-dd'T'HH:mm:ss+08:00");

  var stats = {
    totalVisits: totalVisits,
    todayVisits: todayVisits,
    uniqueIPs: uniqueIPs,
    topLocations: topLocations,
    topCountries: topCountries,
    last7Days: last7,
    generatedAt: generatedAt,
  };
  return stats;
}

function emptyStats_(todayStr) {
  var last7 = [];
  var base = new Date();
  for (var i = 6; i >= 0; i--) {
    var d = new Date(base.getTime() - i * 86400000);
    last7.push({ date: Utilities.formatDate(d, "Asia/Shanghai", "yyyy-MM-dd"), count: 0 });
  }
  return {
    totalVisits: 0, todayVisits: 0, uniqueIPs: 0,
    topLocations: [], topCountries: [], last7Days: last7,
    generatedAt: "",
  };
}

/* ============================================================
 *  工具
 * ==========================================================*/
function getOrCreateSheet_() {
  // 1) 优先找现有电子表格（避免每次新建）
  var files = DriveApp.searchFiles(
    'mimeType = "application/vnd.google-apps.spreadsheet" and title = "' + SPREADSHEET_NAME + '"'
  );
  var ss;
  if (files.hasNext()) {
    ss = SpreadsheetApp.open(files.next());
  } else {
    ss = SpreadsheetApp.create(SPREADSHEET_NAME);
    // 新建的默认放在"我的云端硬盘"根目录；下面尝试把权限设为只有你
    ss.addEditor(Session.getEffectiveUser());
  }
  var sh = ss.getSheetByName(SHEET_NAME);
  if (!sh) {
    sh = ss.insertSheet(SHEET_NAME);
    // 写表头
    sh.getRange(1, 1, 1, COLUMNS.length).setValues([COLUMNS]);
    // 首行加粗 + 冻结
    sh.getRange(1, 1, 1, COLUMNS.length).setFontWeight("bold");
    sh.setFrozenRows(1);
    // 列宽
    sh.setColumnWidths(1, COLUMNS.length, 160);
    sh.setColumnWidth(1, 200);  // 时间
    sh.setColumnWidth(8, 500);  // UA
    sh.setColumnWidth(9, 320);  // referer
  }
  return sh;
}

function maskIp_(ip) {
  if (!ip) return "";
  ip = String(ip);
  if (/^\d+\.\d+\.\d+\.\d+$/.test(ip)) return ip.replace(/\.\d+$/, ".*");
  if (ip.indexOf(":") > -1) return ip.split(":").slice(0, 3).join(":") + ":***";
  return ip;
}

function buildLoc_(c, r, city, org) {
  var p = [];
  if (c) p.push(c);
  if (r && r !== c) p.push(r);
  if (city && city !== r) p.push(city);
  if (!p.length && org) p.push(org);
  return p.join(" · ");
}

function truncate_(s, n) { return (s || "").toString().slice(0, n); }

function keysByCount_(obj, topN) {
  var arr = [];
  for (var k in obj) if (Object.prototype.hasOwnProperty.call(obj, k)) arr.push({ name: k, count: obj[k] });
  arr.sort(function (a, b) { return b.count - a.count; });
  return arr.slice(0, topN);
}

/* ---------- HTTP 响应工厂（CORS 全开 · GitHub Pages 跨域可调用） ---------- */
function json(obj, statusCode) {
  var text = JSON.stringify(obj, null, 2);
  var output = ContentService.createTextOutput(text)
    .setMimeType(ContentService.MimeType.JSON);
  // Apps Script 官方没有自定义 header API，但默认 CORS 返回
  // Access-Control-Allow-Origin: * 是开启的（Web App = anyone 场景）
  // X-Content-Type-Options: nosniff 也是默认的
  return output.setHeaders({
    // Apps Script 可能不支持自定义头；但不设置也不影响 fetch（mode:cors 可用）
    "X-Frame-Options": "DENY",
  });
}
function plain_(text) {
  return ContentService.createTextOutput(text)
    .setMimeType(ContentService.MimeType.TEXT);
}

/* ============================================================
 *  调试函数（在 Apps Script 编辑器里点 ▶️ Run 用来手动测试）
 * ==========================================================*/
function testSetup() {
  var sh = getOrCreateSheet_();
  Logger.log("Spreadsheet: " + sh.getParent().getUrl());
  Logger.log("Sheet: " + sh.getName() + ", rows = " + (sh.getLastRow() - 1));
}
function testStats() {
  var s = computeStats_();
  Logger.log("total=" + s.totalVisits + ", today=" + s.todayVisits + ", uniq=" + s.uniqueIPs);
  Logger.log("Top 3 locations: " + JSON.stringify(s.topLocations.slice(0, 3)));
}
