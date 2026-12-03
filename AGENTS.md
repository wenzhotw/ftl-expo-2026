# AGENTS.md

給在這個 repo 工作的 AI agent（Claude Code、Codex、Cursor 等）的守則。架構與資料欄位的完整說明在 [README.md](README.md)。

## 先知道

- 沒有建置流程。網站就是 `index.html`（HTML、CSS、JavaScript 都在裡面）加上 `img/`。不要引入框架、打包工具或 npm 套件。
- 內容資料在 `index.html` 的 `<script>` 開頭：`Z`（展區）、`D`（海報，一位作者一列，10 欄）、`TXT`（沒有圖時的摘要）。卡片、展區、展台、搜尋、燈箱都由它們產生，改內容先改資料，不要把內容寫死在 HTML。
- 整段 script 包在 `{ }` 裡，常數不是全域變數。`tests/check.py` 直接解析原始碼讀資料。
- 在本機看頁面：`python3 -m http.server 8000`。

## 修改規則

- `D` 依 `Z` 的展區順序分組排列。編號是 `P` 加兩位數字，圖檔是 `img/t/<編號>.jpg`（480 寬）與 `img/f/<編號>.jpg`（1500 寬），一律用 `tools/make_images.py` 產生；印刷版 PDF 有出血時加 `--bleed-mm 3`。
- 系所欄只寫主修系所，不寫年級。
- 兩個「立即報名」連結要一致；主辦單位在 `#kvOrg` 與 `.evorg` 各有一份，要一致。
- 增減或改名展區時，也要改主視覺 `.kv-strip .zl` 的連結、「五大展區」字樣與「逛線上展區」按鈕的錨點。
- 中文文案用全形標點（，。：；（）？！），不要用破折號。
- 外部資源只用 Google Fonts。不要載入外站圖片、腳本或 iframe，claude.ai 的預覽會擋；影片是例外，已經做成封面連結，只在頁面沒有被嵌入時才換成播放器。
- 保留這些行為：`prefers-reduced-motion`、至少 44 px 的觸控目標、`focus-visible` 外框、燈箱的焦點限制、淺色與深色（`light-dark()` 與 `<html data-theme>`）。
- 不要新增海報上沒有的個人資料；海報原始 PDF 不進 repo。

## 完成前

1. `python3 tests/check.py` 全部通過（目前 90 項；用本機 Chrome 時加 `CHROME=/usr/bin/google-chrome`）。
2. 新功能請在 `tests/check.py` 補上對應的檢查。
3. 在 390、720、1280 px 三種寬度各看一次畫面。
