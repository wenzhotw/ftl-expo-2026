# FTL Expo 2026｜連結未來 Connect Future 線上展廳

政大金融科技創新實驗室（NCCU FinTech Innovation Lab）2026 年度成果展暨金融科技人才交流會的線上展廳。35 位成員的期末個人海報分成五個展區，可以搜尋、旋轉瀏覽、放大閱讀，頁面下方是活動資訊、預告影片與報名連結。

- 目前的公開預覽：https://claude.ai/artifact/GLXcAo6KZNUy8aGh6gM1SD
- 活動：2026 年 12 月 9 日（三）18:10 入場，N24 台北方舟 1F
- 報名：https://www.accupass.com/event/2611260605301250721080

整個網站是一個 `index.html` 加上 `img/` 圖檔，沒有框架、沒有建置流程，丟到任何靜態主機都能跑。用 AI agent 修改前，請先讀 [AGENTS.md](AGENTS.md)。

## 快速開始

```bash
git clone https://github.com/wenzhotw/ftl-expo-2026
cd ftl-expo-2026
python3 -m http.server 8000
# 瀏覽器打開 http://localhost:8000
```

## 檔案結構

```
index.html            整個網站：HTML、CSS、JavaScript 都在這個檔案
img/t/P01.jpg ...     卡片與旋轉展台用的縮圖，480 x 680
img/f/P01.jpg ...     燈箱與放大閱讀用的大圖，1500 x 2124
img/ftl-logo.png      favicon，以及展台海報背面的 logo
tools/make_images.py  把海報 PDF 轉成上面兩種尺寸的圖
tests/check.py        Playwright 功能檢查（90 項）
AGENTS.md             給 AI agent 的工作守則（CLAUDE.md 會引用它）
.nojekyll             讓 GitHub Pages 直接提供檔案，不經過 Jekyll
```

## 頁面結構（由上到下）

| 區塊 | 選擇器 | 內容 |
|---|---|---|
| 主視覺 | `header#kv` | 展區連結列 `.kv-strip`、標題「連結未來」、活動日期 `.kv-date`、兩個按鈕 `.kv-cta`、桌機右側的線條玫瑰圖 `canvas#ros`（1100 px 以上才畫） |
| 旋轉展台 | `#turn`、`#stage`、`#ring` | 3D 環形展台，海報會自己轉，可拖曳、可按左右鍵，正前方的海報顯示在 `#now` |
| 主辦單位 | `#kvOrg` | 主辦、共同主辦、指導單位三個連結 |
| 工具列 | `#tools` | 展區籤 `#chips`（由資料產生）與搜尋框 `#q`；900 px 以上會黏在頂端 |
| 展區 | `main#zones` | 每個展區一個 `section`，id 就是展區 id；卡片是 `.card[data-id=p33]` |
| 活動資訊 | `section#event` | 介紹、出席貴賓、時間地點、報名按鈕、預告影片 `#vfac`、議程 `.agenda`、主辦單位 `.evorg`、背景線條 `canvas#evg` |
| 頁尾 | `footer.foot` | 單位與連結 |
| 燈箱 | `#lb` | 點任何海報後開啟的對話框：大圖、作者資訊、上一張下一張、放大閱讀、原始 PDF |

## 資料：改內容多半只要動這三個常數

`<script>` 一開頭有 `Z`、`D`、`TXT` 三個常數。卡片、展區數量、展台、搜尋、燈箱、主視覺上的總人數都由它們產生，不用另外改 HTML。整段 script 包在 `{ }` 區塊裡，所以這些常數不是全域變數。

### `Z`：展區

```js
{id:'green', name:'永續與數位資產', c:'#0f9a72', intro:'碳權上鏈、租屋族的太陽能……'}
```

| 欄位 | 說明 |
|---|---|
| `id` | 展區的 section id 與網址錨點，例如 `#green` |
| `name` | 展區名稱，展區標題、展區籤、燈箱都會用到 |
| `c` | 展區代表色，用在圓點、卡片與展台 |
| `intro` | 展區開頭的介紹文字 |

目前五個展區：

| id | 名稱 | 色碼 |
|---|---|---|
| `green` | 永續與數位資產 | `#0f9a72` |
| `invest` | 投資與資產分析 | `#1a56f0` |
| `pay` | 支付與信用 | `#e2600f` |
| `risk` | 保險與風控 | `#6a4fd8` |
| `cross` | 跨域探索 | `#5b6787` |

主視覺上方的展區連結列 `.kv-strip .zl`、「五大展區」字樣，以及「逛線上展區」按鈕的錨點是直接寫在 HTML 裡的。增減或改名展區時，這幾處要一起改。

### `D`：海報，一位作者一列

```js
['P33','green','施宥丞','Craig','科技管理與智慧財產研究所','一碳究竟 Carbon RWA','讓每一噸碳權，都能回到權威來源。','連結企業、第三方查驗……','<Google Drive 檔案 ID>',1]
```

| 位置 | 欄位 | 說明 |
|---|---|---|
| 0 | 編號 | `P` 加兩位數字。圖檔名用大寫（`img/t/P33.jpg`），卡片 `data-id` 與網址用小寫（`#p33`） |
| 1 | 展區 | `Z` 裡的展區 id |
| 2 | 姓名 | 中文姓名 |
| 3 | 英文名 | 沒有就給空字串 `''` |
| 4 | 系所 | 只寫主修系所，不寫年級 |
| 5 | 專案名稱 | 卡片上的大字 |
| 6 | 主標 | 海報上的主標或一句話 |
| 7 | 說明 | 一兩句話，顯示在燈箱，也會被搜尋 |
| 8 | Drive ID | 「開啟原始 PDF」會連到 `https://drive.google.com/file/d/<ID>/view` |
| 9 | 有圖 | `1`：`img/t` 與 `img/f` 都有圖。`0`：沒有圖，改顯示 `TXT` 的摘要卡 |

`D` 要依照 `Z` 的展區順序排，同一展區的人排在一起。展區內的順序就是卡片、旋轉展台、燈箱上一張下一張的順序。`tests/check.py` 會檢查這條規則。

### `TXT`：沒有圖時的摘要卡

```js
const TXT={P14:['第一點','第二點','第三點'], ...};
```

`D` 第 9 欄是 `0` 的海報會顯示一張深藍色摘要卡：專案名稱、主標、姓名、這三點，加上「原始檔較大，點開查看 PDF」。目前 35 張都有圖，`TXT` 留著備用。

## 常見修改

### 新增或更新一張海報

1. 轉圖：

   ```bash
   python3 tools/make_images.py 海報.pdf P36
   python3 tools/make_images.py 海報_A1印刷.pdf P36 --bleed-mm 3   # 印刷版四邊有 3 mm 出血
   ```

   工具會把第 1 頁渲染成約 3000 px 寬，再縮成 1500 px 與 480 px 兩張 JPG。PDF 尺寸剛好是 A 系列加出血時，它會提醒你加 `--bleed-mm`。需要 poppler-utils 與 Pillow。

2. 在 `D` 對應展區的最後加一列，第 9 欄填 `1`。
3. 跑 `python3 tests/check.py`。

### 改活動資訊

- 介紹、出席貴賓、時間地點服裝報名、議程：`section#event` 裡的 `.evlead`、`.evguest`、`.evfacts`、`.agenda`。
- 主視覺上的日期與時間：`.kv-date`。
- 報名連結出現在兩個「立即報名」按鈕（主視覺 `.kv-cta` 與活動區 `.btn.big`），要一起改，測試會檢查兩者一致。

### 改主辦單位

主視覺 `#kvOrg` 與活動區 `.evorg` 各有一份，順序與連結要一致，測試會比對。

### 換預告影片

改 `#vfac` 的 `href`、`data-yt`（YouTube 影片 ID）與 `data-title`。影片區平常是一張設計過的封面連結，不會先載入 YouTube：

- 網頁直接開在瀏覽器分頁（GitHub Pages、自己的網站）時，點封面會原地換成 `youtube-nocookie.com` 播放器並自動播放。
- 網頁被嵌在別人的 iframe 裡時（例如 claude.ai 的預覽，會擋外站 iframe），點封面就是一般連結，開到 YouTube 觀看。判斷方式是 `window.self !== window.top`。

### 改配色、字體

`:root` 的 CSS 變數：

| 變數 | 用途 |
|---|---|
| `--bg`、`--ink`、`--card`、`--line`、`--mute` | 頁面底色、文字、卡片、分隔線、次要文字，用 `light-dark()` 同時定義淺色與深色 |
| `--cream` `#ece7d8`、`--red` `#c64e3d`、`--sky` `#9db5ec` | 主視覺的米白、朱紅、天藍 |
| `--sans`、`--serif`、`--geo`、`--cond` | Noto Sans TC、Noto Serif TC、Montserrat、Barlow Condensed |

主視覺與活動區固定是皇家藍 `#182b65`。字體由 `<head>` 裡的 Google Fonts 連結載入，連不上時會改用系統字型。

## 技術細節

### 網址與路由

- `#p33` 開啟 P33 的燈箱；關閉燈箱後網址變成 `#browse`。
- `#green`、`#invest` 等是展區錨點，`#event` 是活動資訊。
- 只用單純的 `#名稱`，因為 claude.ai 的預覽只會在網址與頁面之間傳遞這種 hash。

### 旋轉展台

- 純 CSS 3D：`#ring` 用 `translateZ(-R) rotateX(-TILT) rotateY(角度)` 轉動，每個 `.slot` 用 `rotateY(--a) translateZ(--r)` 站在圓環上。
- 寬度 640 px 以上 20 格，以下 14 格。半徑 `R` 由海報寬度算出，讓相鄰海報剛好排滿一圈。
- 格子比海報少，所以每一格顯示的是「虛擬位置」：`fill()` 讓面向觀眾那半圈的格子永遠顯示正確的海報，整圈像一扇看得到全部 35 張的無限窗口。順序是 `Z` 的展區順序。
- 動畫在 `requestAnimationFrame` 的 `tick()` 裡算：自動旋轉速度 `AUTO`，滑鼠停在展台上、鍵盤聚焦、或使用者設定減少動態時會停下。拖曳有慣性；左右按鈕與方向鍵用 `seek()` 平滑轉到下一格。
- 展台離開畫面或燈箱開著時，`IntersectionObserver` 與 `html.lock` 會讓動畫迴圈停止，不耗電。
- 點正前方的海報或 `#now` 會開燈箱；點背面的格子會把那張轉到正前方。

### 燈箱

- 開啟時海報從原本的卡片或展台位置浮起放大，關閉時回到原位。焦點會移進對話框、Tab 鍵被限制在框內，關閉後回到原本的卡片。
- `Esc` 關閉，左右方向鍵或手機左右滑動換上一張下一張。
- 先用縮圖當背景佔位，大圖載完再淡入。
- 放大閱讀：點或輕觸海報的哪裡，就從那裡放大到 1500 px 寬；按住拖曳可以移動（pointer events 加 `touch-action:none`）；不拖曳直接點一下就縮回。「放大閱讀」按鈕會從上緣中央放大。手機放大時，下方資訊欄會先收起來。

### 搜尋與導覽

- `#q` 會比對姓名、英文名、系所、專案名稱、主標、說明與展區名稱，沒有結果的展區會隱藏，並顯示符合張數。
- 展區籤由 `Z` 產生並附人數，捲動時會標出目前所在的展區。
- 用滑鼠時卡片會朝游標微微傾斜。

### 線條圖

主視覺的玫瑰圖（`drawRos`）與活動區背景（`drawG`）是用 canvas 畫的幾何紋路，只在尺寸改變時重畫，不是圖片檔。

### 主題與無障礙

- 淺色、深色跟著系統；`<html data-theme="light">` 或 `"dark"` 可以強制指定（claude.ai 的預覽會設定這個屬性）。
- `prefers-reduced-motion: reduce` 時，展台不自動轉、海報不漂浮、燈箱不做動畫，按鈕仍然可用。
- 觸控目標至少 44 px，所有可操作元素都有 `focus-visible` 外框，燈箱是 `role="dialog"` 加 `aria-modal`。
- 主要斷點：600、640（展台格數）、700、760、860、900、1100 px。

### 外部資源

只有 Google Fonts。沒有任何 JavaScript 函式庫。所有圖片都是 repo 裡的檔案，因為 claude.ai 的預覽會擋外站圖片與 iframe；影片的處理方式見上面「換預告影片」。

## 測試

```bash
pip install playwright
python3 -m playwright install chromium
python3 tests/check.py
# 要用本機的 Chrome：CHROME=/usr/bin/google-chrome python3 tests/check.py
```

`tests/check.py` 會自己起一個本機伺服器，從 `index.html` 讀出 `Z` 與 `D`，再用 1280、720、390 三種寬度實際操作頁面。涵蓋資料規則、圖檔尺寸、版面不溢出、旋轉展台、燈箱、放大與拖曳、搜尋、展區籤、影片、減少動態與深淺色，全部通過時 exit code 是 0。新增或刪除海報不需要改測試。

## 部署

- GitHub Pages：repo 的 Settings → Pages → Source 選 Deploy from a branch，分支 `main`、資料夾 `/ (root)`。網址會是 `https://wenzhotw.github.io/ftl-expo-2026/`。
- 其他靜態主機：上傳 `index.html` 與整個 `img/` 資料夾即可，路徑都是相對路徑。

## 內容與隱私

- 海報的著作權屬於各位作者。海報上有學號、Email、QR code 等聯絡資訊，轉載或另作他用前，請先取得本人同意。
- 作者要求撤下時：刪掉 `D` 裡那一列，並刪除 `img/t`、`img/f` 的圖檔。
- 海報原始 PDF 不要放進 repo（`.gitignore` 已排除 `*.pdf`）。
