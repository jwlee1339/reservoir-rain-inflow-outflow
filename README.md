# 翡翠水庫降雨逕流歷線圖產生器

這是一個 Python 應用程式，用於從 MSSQL 資料庫中讀取翡翠水庫的降雨及流量觀測資料，經過處理與內插後，產生降雨逕流歷線圖。

此工具提供了一個 Streamlit 網頁介面，讓使用者可以方便地查詢不同時間區段的資料並視覺化結果。同時，它也保留了原始的命令列操作模式。

## 主要功能

- **互動式網頁介面**：透過 Streamlit 建構，操作直觀方便。
- **自訂時間查詢**：可自訂查詢的開始與結束日期時間。
- **多重時間間隔**：支援 10 分鐘或 60 分鐘的時間間隔。
- **自動化資料處理**：
  - 自動從 MSSQL 資料庫讀取跨年份的資料。
  - 對缺漏的流量資料進行線性內插。
  - 處理後的資料可下載為文字檔。
- **強大的視覺化**：
  - 繪製包含流量、降雨與水位的歷線圖。
  - 自動標示洪峰流量。
  - 可選擇繪製整個查詢區段，或自動尋找並繪製前三大降雨事件。
- **資料統計與預覽**：提供資料處理過程的統計數據及處理後資料的表格預覽。

## 環境需求

- Python 3.8+
- [ODBC Driver 17 for SQL Server](https://docs.microsoft.com/en-us/sql/connect/odbc/download-odbc-driver-for-sql-server)
- 其他 Python 套件請見 `requirements.txt`

## 安裝步驟

1.  **複製專案庫**
    ```bash
    git clone <your-repository-url>
    cd GetYRes_py
    ```

2.  **安裝必要的 Python 套件**
    建議在虛擬環境中進行安裝：
    ```bash
    # 建立虛擬環境 (可選)
    python -m venv venv
    # 啟用虛擬環境 (Windows)
    .\venv\Scripts\activate
    # 啟用虛擬環境 (macOS/Linux)
    # source venv/bin/activate

    # 安裝套件
    pip install -r requirements.txt
    ```

## 設定

本專案需要連接到 MSSQL 資料庫。請設定以下環境變數以配置資料庫連線。這比將密碼直接寫在程式碼中更安全。

```bash
# Windows (Command Prompt)
set DB_HOST="your_database_host"
set DB_USER="your_username"
set DB_PASS="your_password"

# Windows (PowerShell)
$env:DB_HOST="your_database_host"
$env:DB_USER="your_username"
$env:DB_PASS="your_password"

# macOS / Linux
export DB_HOST="your_database_host"
export DB_USER="your_username"
export DB_PASS="your_password"
```

> **注意**: 如果您未設定環境變數，程式將會使用 `program.py` 中寫死的預設值。強烈建議不要在生產環境中這麼做。

## 使用方式

### 1. 網頁介面 (建議)

在專案根目錄下，執行以下指令啟動 Streamlit 應用程式：

```bash
streamlit run app.py
```

接著在瀏覽器中開啟顯示的網址 (通常是 `http://localhost:8501`)，即可開始使用。

### 2. 命令列介面 (CLI)

您也可以使用傳統的命令列方式執行，程式會提示您輸入時間範圍。

```bash
python program.py
```

## 專案結構

- `app.py`: Streamlit 網頁應用的主程式。
- `program.py`: 核心資料處理邏輯與命令列介面的進入點。
- `plot_hydrograph.py`: 負責繪製歷線圖的模組。
- `get_reservoir_from_mssql.py`: 負責從 MSSQL 資料庫查詢資料的類別。
- `connect_mssql.py`: 資料庫連線的底層封裝。
- `inflow_data.py` / `rain_data.py`: 用於儲存與處理流量和降雨資料的資料類別。
- `gen_datetime_utils.py`: 產生時間序列的工具函式。
- `requirements.txt`: 專案的 Python 相依套件列表。
- `Results/`: 存放由程式產生的資料文字檔。
