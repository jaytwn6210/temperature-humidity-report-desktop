# 溫濕度分析報表 Windows 桌面版

Python 與 pywebview 封裝既有的離線 HTML 報表；匯入的 `.xlsx`、`.csv` 僅在程式執行期間解析，關閉後需重新匯入。程式啟動時必須成功查詢 [GitHub Releases](https://github.com/jaytwn6210/temperature-humidity-report-desktop/releases)；若有新版，必須先完成更新。無網路或檢查／下載失敗時只能重試或關閉。

## 本機開發

Windows x64、Python 3.12、Node.js 24 與 .NET 8 SDK：

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-build.txt
dotnet tool install --global vpk --version 1.2.161
node tests/report.cjs
python -m unittest discover -s tests -v
.\build.ps1 -Package
```

`build.ps1` 產生 PyInstaller `--onedir` 輸出與 Velopack 安裝包。安裝包在 `Releases/`；不可將 `dist/` 內的可執行檔單獨當作正式安裝版，因為它沒有 Velopack 安裝位置。

供使用者下載的安裝檔為 `Temperauter & Humidity-Setup-vX.Y.Z.exe`，由 `version.py` 的版本號自動產生並直接上傳至 Release。執行後會先顯示安裝位置選擇視窗，再將指定路徑交給 Velopack Setup 安裝。GitHub 會把資產檔名中的 ` & ` 改成 `.`，但 Release 顯示名稱保留原樣。Velopack 原始命名的 Setup 仍保留供更新與發布工具使用；不產生 ZIP 壓縮檔。

## 發布

單一版本來源為 `version.py`。更新版本後推送程式碼和相同版本的 `vX.Y.Z` 標籤；GitHub Actions 執行測試、建立安裝包與更新包，並發布 Release。首次安裝須下載最新 Release 的 Setup；此前直接使用 HTML 的使用者不會自動收到更新。之後更新由程式啟動時檢查。

`v1.0.1` 修正桌面視窗的列印按鈕，改由 WebView2 開啟原生列印預覽。開發時可執行 `python tests/visual_preview.py`，用合成讀數人工檢查圖表與 A4 橫式單頁預覽；此測試程式不會放進安裝包。

`v1.0.2` 使用 `assets/Temperature_Humidity.ico` 作為程式執行檔及 Windows 安裝程式圖示，並提供帶版本號的 Setup 檔案名稱。

`v1.0.3` 的安裝入口允許使用者選擇安裝資料夾，安裝與後續更新仍由 Velopack 處理。

`v1.0.4` 在更新下載期間顯示動態進度畫面。百分比與容量取自 Velopack 寫入的更新暫存檔，速度與預估時間依實際位元組變化計算；下載完成後切換至驗證與安裝狀態。更新在背景執行，且不保存報表匯入的原始檔案。

`v1.0.5` 在下載失敗時清除過時的速度與剩餘時間，重新檢查時同步重設無障礙進度值。

公開 Git 倉庫與安裝包只包含程式碼及合成測試資料，不包含設備原始讀數。現有原始資料及工作區中其他檔案均留在原處。此版本尚未設定程式碼簽章；Windows 可能顯示未受信任的發行者提示。
