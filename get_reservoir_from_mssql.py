# get_reservoir_from_mssql.py
# 從 MSSQL 資料庫讀取水庫流量及降雨資料
# 2025.10.06 by manysplendid

from datetime import datetime
from connect_mssql import Connect_MSSQL
from rain_data import RainData
from inflow_data import InflowData

class Get_reservoir_from_mssql:
    def __init__(self, host, user, password):
        self.host = host
        self.user = user
        self.password = password
        self.mssql = None

    def _get_query_string_rain(self, db_name: str, start: datetime, end: datetime,
                                area_no: str, interval_minutes: int) -> str:
        """產生降雨資料的 SQL 查詢指令
        參考資料表: QPESUMS_Area25_INFO_HR
        參數: area_no: 集水區編號 (09: 翡翠, 05: 石門)
        參數: db_name: 資料庫名稱 (Y2024, Y2025, ...)
        參數: start, end: 查詢的時間區間
        只取整點的資料 (minute = 0)
        依 FCST_Begin_Time 欄位排序
        例如:
        SELECT Area_NO, FCST_Begin_Time, OBS_Rainfall
        FROM [Y2024].[dbo].[QPESUMS_Area25_INFO_HR]
        WHERE FCST_Begin_Time >= '2024-01-01 00:00:00'
        AND FCST_Begin_Time <= '2024-12-31 23:59:59'
        AND Area_NO = '09'
        AND DATEPART(minute, FCST_Begin_Time) = 0
        ORDER BY FCST_Begin_Time
        """
        if interval_minutes == 60:
            minute_condition = "AND DATEPART(minute, FCST_Begin_Time) = 0"
        elif interval_minutes == 10:
            minute_condition = "AND DATEPART(minute, FCST_Begin_Time) % 10 = 0"
        else: # 預設為每小時
            minute_condition = "AND DATEPART(minute, FCST_Begin_Time) = 0"

        return (
            f"SELECT Area_NO, FCST_Begin_Time, OBS_Rainfall"
            f" FROM [{db_name}].[dbo].[QPESUMS_Area25_INFO_HR]"
            f" WHERE FCST_Begin_Time >= '{start:%Y-%m-%d %H:%M:%S}'"
            f" AND FCST_Begin_Time <= '{end:%Y-%m-%d %H:%M:%S}'"
            f" AND Area_NO = '{area_no}'"
            f" {minute_condition}"
            f" ORDER BY FCST_Begin_Time"
        )

    def _get_query_string_inflow(self,res_no: str,db_name: str, start: datetime,
                                  end: datetime, interval_minutes: int) -> str:
        """產生流量資料的 SQL 查詢指令
        參考資料表: View_RES
        參數: res_no: 水庫編號 (10205: 翡翠, 10201: 石門)
        參數: db_name: 資料庫名稱 (Y2024, Y2025, ...)
        參數: start, end: 查詢的時間區間
        只取整點的資料 (minute = 0)
        依 Date_Time 欄位排序
        例如:
        SELECT Res_No, Date_Time, Stage, Inflow, Discharge
        FROM [Y2024].[dbo].[View_RES]
        WHERE Date_Time >= '2024-01-01 00:00:00'
        AND Date_Time <= '2024-12-31 23:59:59'
        AND DATEPART(minute, Date_Time) = 0
        ORDER BY ST_NO, Date_Time
        """
        if interval_minutes == 60:
            minute_condition = "AND DATEPART(minute, Date_Time) = 0"
        elif interval_minutes == 10:
            minute_condition = "AND DATEPART(minute, Date_Time) % 10 = 0"
        else: # 預設為每小時
            minute_condition = "AND DATEPART(minute, Date_Time) = 0"

        return (
            f"SELECT Res_No, Date_Time, Stage, Inflow, Discharge"
            f" FROM [{db_name}].[dbo].[View_RES]"
            f" WHERE Date_Time >= '{start:%Y-%m-%d %H:%M:%S}'"
            f" AND Date_Time <= '{end:%Y-%m-%d %H:%M:%S}'"
            f" AND Res_No = '{res_no}'"
            f" {minute_condition}"
            f" ORDER BY Res_No, Date_Time"
        )

    def get_rainfall_data(self, start: datetime, end: datetime, obs_rain: RainData,
                           area_no: str = '09', interval_minutes: int = 60) -> int:
        """從 DB 讀取指定時間範圍的降雨資料，能處理跨年份查詢。"""
        all_rows = []
        # Connect once to the database for the starting year.
        self.mssql = Connect_MSSQL(self.host, self.user, self.password, f"Y{start.year}")

        for year in range(start.year, end.year + 1):
            db_name = f"Y{year}"
            query_start = max(start, datetime(year, 1, 1, 0, 0, 0))
            query_end = min(end, datetime(year, 12, 31, 23, 59, 59))

            sql = self._get_query_string_rain(db_name, query_start, query_end, area_no, interval_minutes)
            rows = self.mssql.ms_query(sql)
            if rows:
                all_rows.extend(rows)

        if all_rows:
            print(f"Total {len(all_rows)} rainfall records found.")
            code = obs_rain.retrieve_data(all_rows)
            if code == -1:
                print("Error in retrieve_data() for rainfall!")
            else:
                print("成功讀取觀測降雨!")
            return code
        else:
            print("No rainfall data found for the specified period.")
            return -1

    def get_inflow_data(self, start: datetime, end: datetime, obs_flow: InflowData,
                         res_no: str = '10205', interval_minutes: int = 60) -> int:
        """從 DB 讀取指定時間範圍的流量資料，能處理跨年份查詢。"""
        all_rows = []
        # Connect once to the database for the starting year.
        self.mssql = Connect_MSSQL(self.host, self.user, self.password, f"Y{start.year}")

        for year in range(start.year, end.year + 1):
            db_name = f"Y{year}"
            query_start = max(start, datetime(year, 1, 1, 0, 0, 0))
            query_end = min(end, datetime(year, 12, 31, 23, 59, 59))

            sql = self._get_query_string_inflow(res_no, db_name, query_start, query_end, interval_minutes)
            rows = self.mssql.ms_query(sql)
            if rows:
                all_rows.extend(rows)

        if all_rows:
            print(f"Total {len(all_rows)} inflow records found.")
            code = obs_flow.retrieve_data(all_rows)
            if code == -1:
                print("Error in retrieve_data() for inflow!")
            else:
                print("成功讀取觀測流量!")
            return code
        else:
            print("No inflow data found for the specified period.")
            return -1

"""
SELECT Area_NO, FCST_Begin_Time, OBS_Rainfall
FROM Y2024.dbo.QPESUMS_Area25_INFO_HR;

SELECT Res_No, Date_Time, Stage, Inflow, Discharge
FROM Y2024.dbo.View_RES;
"""