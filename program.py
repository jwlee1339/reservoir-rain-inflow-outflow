# program.py
# 水庫入流及放流量預測程式
# 讀取 MSSQL 資料庫的降雨及流量資料，並輸出成文字檔
# 2025.10.07 by manysplendid

import sys
import os
from datetime import datetime, timedelta
import subprocess
from typing import List, Tuple

from get_reservoir_from_mssql import Get_reservoir_from_mssql
from rain_data import RainData
from inflow_data import InflowData, interpolate_linear
import gen_datetime_utils
from io import StringIO
import pandas as pd
from plot_hydrograph import CATCHMENT_NAME

# --- 設定 ---
# 警告: 在生產環境中，不應將密碼等敏感資訊硬式編碼。
# 建議使用環境變數或專門的密鑰管理工具。
# 從環境變數讀取，如果未設定則使用預設值
HOST = os.getenv("DB_HOST", "211.23.167.210")
USER = os.getenv("DB_USER", "manysplendid")
PASS = os.getenv("DB_PASS", "27084260")

DEFAULT_START_STRING = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d %H:%M")
DEFAULT_END_STRING = datetime.now().strftime("%Y-%m-%d %H:%M")

# 翡翠水庫流量站編號
RESERCOIR_ID = "10205"
# 翡翠水庫集水區編號
AREA_NO = "09"


def parse_user_input(args: List[str]) -> Tuple[str, str]:
    """解析使用者輸入或命令列參數以取得開始和結束時間"""
    if len(args) > 2:
        return args[1], args[2]
    
    start_str = input(f"請輸入開始日期及時間 [{DEFAULT_START_STRING}]: ") or DEFAULT_START_STRING
    end_str = input(f"請輸入結束日期及時間 [{DEFAULT_END_STRING}]: ") or DEFAULT_END_STRING
    
    return start_str, end_str

def format_data_for_print(datetimes: List[datetime], **kwargs) -> str:
    """將時間序列資料格式化為字串"""
    if not datetimes:
        return "NoData!"
    
    lines = []
    # 取得第一個 kwarg 的長度作為迴圈次數
    num_records = len(next(iter(kwargs.values())))

    for i in range(num_records):
        line = f"{datetimes[i]:%Y/%m/%d %H:%M}"
        line += "".join([f" {values[i]:8.2f}" for name, values in kwargs.items()])
        lines.append(line)
    return "\n".join(lines)

def get_time_range() -> Tuple[datetime, datetime]:
    """
    Parses user input for start and end times, with error handling.
    Returns a tuple of (start_time, end_time) or (None, None) on error.
    """
    try:
        start_str, end_str = parse_user_input(sys.argv)
        start_time = datetime.strptime(start_str, "%Y-%m-%d %H:%M")
        end_time = datetime.strptime(end_str, "%Y-%m-%d %H:%M")
        return start_time, end_time
    except ValueError as e:
        print(f"日期時間格式錯誤: {e}", file=sys.stderr)
        return None, None

def process_rainfall_data(sw, res:Get_reservoir_from_mssql , start_time: datetime,
                           end_time: datetime, obs_datetimes: List[datetime], interval_minutes: int) -> Tuple[pd.DataFrame, dict]:
    """Fetches, processes, and writes rainfall data to the file stream."""
    print("正在從資料庫讀取降雨資料...", end='', flush=True)
    obs_rain_list = RainData()
    code = res.get_rainfall_data(start_time, end_time, obs_rain_list, area_no=AREA_NO, interval_minutes=interval_minutes)
    print(" 完成!")
    
    if code == -1:
        return pd.DataFrame(), {}

    print("填補空數據...")
    obs_rain = obs_rain_list.fill_average_rain(obs_datetimes)
    # 列印資料 obs_rain
    print("生成輸出文字檔...")
    rain_output_str = format_data_for_print(obs_datetimes, Rain=obs_rain)

    sw.write("*流量站上游集水區平均雨量 , 網格雨量平均\n")
    sw.write(f"* {datetime.now():%Y/%m/%d %H:%M}\n")
    sw.write(f"{1:6}\n")
    sw.write(f"{'RFETS':<6}\n\n")
    sw.write("[RAIN]\n")
    sw.write("* 觀測雨量 in mm\n")
    sw.write("*\n")
    sw.write("*       DateTime     Rain\n")
    if rain_output_str != "NoData!":
        sw.write(rain_output_str + "\n\n")

    # 計算缺漏值數量
    rain_missing_count = len(obs_datetimes) - len(obs_rain_list.obs_rain)
    stats = {
        'rain_missing': rain_missing_count,
        'rain_total': len(obs_datetimes)
    }

    # Create and return DataFrame
    rain_df = pd.DataFrame({'rainfall_mm': obs_rain}, index=obs_datetimes)
    return rain_df, stats

def process_inflow_data(sw, res: Get_reservoir_from_mssql, start_time: datetime,
                         end_time: datetime, obs_datetimes: List[datetime], interval_minutes: int) -> Tuple[pd.DataFrame, dict]:
    """Fetches, processes, and writes inflow data to the file stream."""
    print("正在從資料庫讀取觀測流量...", end='', flush=True)
    obs_inflow = InflowData()
    code = res.get_inflow_data(start_time, end_time, obs_inflow, res_no=RESERCOIR_ID, interval_minutes=interval_minutes)
    print(" 完成!")
    if code == -1:
        return pd.DataFrame(), {}

    print("取得觀測流量並填補空數據...")
    # 一次性取得所有測站的填補後資料
    q_data, fill_count = obs_inflow.get_and_fill_data([RESERCOIR_ID], obs_datetimes)

    print(f"共找到 {fill_count} 筆原始流量缺漏資料，已填補為 0.0。")

    reservoir_data = q_data.get(RESERCOIR_ID)

    if reservoir_data:
        print("線性內插...")
        inflow, inflow_interpolated_count = interpolate_linear(reservoir_data['flow'])
        stage, stage_interpolated_count = interpolate_linear(reservoir_data['stage'])
        discharge, discharge_interpolated_count = interpolate_linear(reservoir_data['discharge'])
        print(f"共 {inflow_interpolated_count} 筆入流量資料透過線性內插補齊。")
        print(f"共 {stage_interpolated_count} 筆水位資料透過線性內插補齊。")
        print(f"共 {discharge_interpolated_count} 筆放流量資料透過線性內插補齊。")

        stats = {
            'flow_raw_missing': fill_count,
            'flow_interpolated': inflow_interpolated_count,
            'stage_interpolated': stage_interpolated_count,
            'discharge_interpolated': discharge_interpolated_count,
            'flow_total': len(obs_datetimes)
        }
        
        print("生成輸出文字檔...")
        output_str = format_data_for_print(
            obs_datetimes, Inflow=inflow, Stage=stage, Discharge=discharge
        )

        sw.write("[OBSFLOW]\n")
        sw.write("* 觀測資料\n")
        sw.write("* Inflow: cms, Stage: m, Discharge: cms\n")
        sw.write("*\n")
        sw.write("*       DateTime      Inflow   Stage  Discharge\n")
        if output_str != "NoData!":
            sw.write(output_str + "\n")
        
        # Create and return DataFrame
        flow_df = pd.DataFrame({
            'inflow_cms': inflow,
            'stage_m': stage,
            'discharge_cms': discharge
        }, index=obs_datetimes)
        return flow_df, stats
    return pd.DataFrame(), {}

def get_data(start_time: datetime, end_time: datetime, interval_minutes: int) -> Tuple[pd.DataFrame, pd.DataFrame, str, dict]:
    """
    Core data fetching and processing logic.
    Returns rain DataFrame, flow DataFrame, and the output text content.
    """
    # --- 設定輸出檔案 ---
    output_dir = "Results"
    os.makedirs(output_dir, exist_ok=True)
    fn_name_only = f"{start_time:%Y%m%d%H%M}_{end_time:%Y%m%d%H%M}_rain_inflow_outflow.txt"
    fn_out = os.path.join(output_dir, fn_name_only)

    # Use StringIO to capture text output in memory
    sw = StringIO()
    sw.write(f"* 輸出檔案 : {fn_out}\n")

    # 產生日期時間 LIST
    if interval_minutes == 10:
        obs_datetimes = gen_datetime_utils.gen_obs_time_10min(start_time, end_time)
    else:
        interval_minutes = 60
        obs_datetimes = gen_datetime_utils.gen_obs_time_hourly(start_time, end_time)

    res = Get_reservoir_from_mssql(HOST, USER, PASS)

    rain_df, rain_stats = process_rainfall_data(sw, res, start_time, end_time, obs_datetimes, interval_minutes)
    flow_df, flow_stats = process_inflow_data(sw, res, start_time, end_time, obs_datetimes, interval_minutes)

    output_text = sw.getvalue()
    # Optionally, write to file as before
    with open(fn_out, 'w', encoding='utf-8') as f:
        f.write(output_text)
    print(f"資料已輸出至文字檔 : {fn_out}")
    
    # 合併統計數據
    all_stats = {**rain_stats, **flow_stats}

    return rain_df, flow_df, output_text, all_stats
    
def main(isplot: bool = False):
    """主執行函式 (CLI版本)"""
    print(f"\r\n* 讀取 {CATCHMENT_NAME} 降雨、入流量及放流量資料 (CLI模式) *")
    print(f"* 今天日期時間 : {datetime.now():%Y/%m/%d %H:%M:%S}")
    
    start_time, end_time = get_time_range()
    if not start_time:
        return
        
    interval_str = input("請輸入時間間隔(分鐘) [60]: ") or "60"
    try:
        interval_minutes = int(interval_str)
    except ValueError:
        interval_minutes = 60
        
    get_data(start_time, end_time, interval_minutes)
    
    if isplot:
        # --- 自動呼叫繪圖腳本 ---
        plot_script_path = "plot_hydrograph.py"
        if os.path.exists(plot_script_path):
            print("\n正在呼叫繪圖腳本...")
            try:
                # 使用 sys.executable 確保使用與當前環境相同的 Python 解譯器
                # This part is now handled by the Streamlit app, but kept for CLI compatibility
                # subprocess.run([sys.executable, plot_script_path, fn_out], check=True)
                print("繪圖完成。")
            except subprocess.CalledProcessError as e:
                print(f"繪圖腳本執行失敗: {e}", file=sys.stderr)
        else:
            print(f"\n找不到繪圖腳本 '{plot_script_path}'，跳過繪圖步驟。")

if __name__ == "__main__":
    # 紀錄現在時間
    start_time = datetime.now()
    main(isplot=True)
    # 計算並顯示總執行時間
    end_time = datetime.now()
    elapsed_time = end_time - start_time
    print(f"程式執行時間: {elapsed_time}")