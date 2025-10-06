# rain_data.py
from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional

@dataclass
class RainDataRecord:
    """Rainfall Data Record"""
    obs_datetime: datetime
    qpesums_rain: float  # QPESUMS average rain in mm
    avg_rain: float      # Theissan average rain in mm

class RainData:
    """Rainfall Data"""
    def __init__(self):
        self.obs_rain: List[RainDataRecord] = []

    def get_obs_rain(self, t: datetime) -> float:
        """取得 t 時刻觀測降雨"""
        # 使用 next 搭配生成器表達式，找到第一個符合條件的紀錄，若無則回傳預設值 0.0
        record = next((r for r in self.obs_rain if r.obs_datetime == t), None)
        return record.avg_rain if record else 0.0

    def print_data(self):
        """Print ALL data"""
        if not self.obs_rain:
            return
        
        sum_q = sum(r.qpesums_rain for r in self.obs_rain)
        sum_t = sum(r.avg_rain for r in self.obs_rain)

        print(f"{'DateTime':<19} {'QPESUMS':>8} {'THISSAN':>8}")
        for record in self.obs_rain:
            print(f"{record.obs_datetime:%Y/%m/%d %H:%M} {record.qpesums_rain:8.2f} {record.avg_rain:8.2f}")
        
        print(f"{len(self.obs_rain)} Records, QPESUM Sum = {sum_q:8.2f}, Thissan Sum = {sum_t:8.2f}")

    def retrieve_data(self, db_rows) -> int:
        """從 DB 查詢結果取出原始資料"""
        self.obs_rain.clear()
        if not db_rows:
            return -1
        
        try:
            for row in db_rows:
                # 根據 SQL 查詢，欄位順序為: Area_NO, Date_Time, FCST_Rainfall, FCST_Begin_Time
                # 我們需要 Date_Time (索引 1) 和 FCST_Rainfall (索引 2)
                obs_datetime = row[1]
                
                try:
                    # 假設 FCST_Rainfall 對應到 qpesums_rain 和 avg_rain
                    rain_value = float(row[2])
                    if rain_value < 0:
                        rain_value = 0.0
                except (ValueError, TypeError):
                    rain_value = 0.0
                
                # 將同一個降雨值指派給兩個欄位，以符合 RainDataRecord 的結構
                self.obs_rain.append(
                    RainDataRecord(obs_datetime, qpesums_rain=rain_value, avg_rain=rain_value)
                )
        except (IndexError, Exception) as e:
            print(f"Error processing row: {row}. Error: {e}")
            return -1
            
        return len(self.obs_rain)

    def fill_average_rain(self, obs_dates: List[datetime]) -> Optional[List[float]]:
        """按照日期時間填入觀測降雨"""
        if obs_dates is None:
            return None
        
        return [self.get_obs_rain(dt) for dt in obs_dates]
