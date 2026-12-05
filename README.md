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

## 發布

單一版本來源為 `version.py`。更新版本後推送程式碼和相同版本的 `vX.Y.Z` 標籤；GitHub Actions 執行測試、建立安裝包與更新包，並發布 Release。首次安裝須下載最新 Release 的 Setup；此前直接使用 HTML 的使用者不會自動收到更新。之後更新由程式啟動時檢查。

`v1.0.1` 修正桌面視窗的列印按鈕，改由 WebView2 開啟原生列印預覽。開發時可執行 `python tests/visual_preview.py`，用合成讀數人工檢查圖表與 A4 橫式單頁預覽；此測試程式不會放進安裝包。

公開 Git 倉庫與安裝包只包含程式碼及合成測試資料，不包含設備原始讀數。現有原始資料及工作區中其他檔案均留在原處。已發布的 `v1.0.1` 尚未簽章；Windows 可能顯示未受信任的發行者提示。

## Windows 程式碼簽章

後續正式版本必須使用可供 Windows 驗證的程式碼簽章憑證。標籤發布流程要求 GitHub Actions secrets `WINDOWS_SIGNING_PFX_BASE64`（PFX 檔案的 Base64 內容）及 `WINDOWS_SIGNING_PFX_PASSWORD`；缺少任一項便停止發布，不會產生新的未簽章 Release。憑證只在臨時 runner 匯入，PFX 暫存檔隨即刪除，不得提交到 Git。

若憑證已安全地安裝在本機使用者憑證存放區，且含有私鑰與 Code Signing 用途，可用 `build.ps1 -Package -RequireSigning -SignThumbprint <40 位憑證指紋>` 製作簽章包。Velopack 會在打包期間簽署程式與安裝器；建置腳本會以 SignTool 驗證 Setup 的簽章和時間戳。硬體憑證若無法匯出為 PFX，須改由可存取該裝置的受控建置機執行簽章，不能把私鑰放進 GitHub runner。
