# connect_mssql.py
import pyodbc
import sys
import logging

# --- Logger Setup ---
# 1. Create a logger for this module
logger = logging.getLogger(__name__)
logger.setLevel(logging.ERROR)  # Set the minimum level of messages to handle

# 2. Create handlers (file and console)
file_handler = logging.FileHandler('db_errors.log', encoding='utf-8')
stream_handler = logging.StreamHandler(sys.stderr)

# 3. Create a formatter and set it for both handlers
formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
file_handler.setFormatter(formatter)
stream_handler.setFormatter(formatter)

class Connect_MSSQL:
    """
    連接 MS SQL 資料庫、執行資料庫指令
    """
    def __init__(self, host, user, password, dbname):
        self.host = host
        self.user = user
        self.password = password
        self.dbname = dbname
        self.conn_str = (
            f"DRIVER={{ODBC Driver 17 for SQL Server}};"
            f"SERVER={self.host};"
            f"DATABASE={self.dbname};"
            f"UID={self.user};"
            f"PWD={self.password};"
        )
        self._conn = None

    def set_db_name(self, db_name):
        """設置新的資料庫名稱並更新連接字串"""
        self.dbname = db_name
        self.conn_str = (
            f"DRIVER={{ODBC Driver 17 for SQL Server}};"
            f"SERVER={self.host};"
            f"DATABASE={self.dbname};"
            f"UID={self.user};"
            f"PWD={self.password};"
        )

    def _get_connection(self):
        """建立並返回一個資料庫連接"""
        try:
            return pyodbc.connect(self.conn_str)
        except pyodbc.Error:
            # Log the error with traceback, but hide the password for security
            safe_conn_str = self.conn_str.split(';')
            safe_conn_str_filtered = [s for s in safe_conn_str if not s.upper().startswith('PWD=')]
            logger.error(f"Database connection failed. Connection params: {';'.join(safe_conn_str_filtered)}", exc_info=True)
            return None

    def ms_query(self, sql: str):
        """執行查詢指令並返回所有結果"""
        conn = self._get_connection()
        if conn is None:
            # _get_connection 內部已經印出錯誤訊息
            return None

        try:
            with conn:
                with conn.cursor() as cursor:
                    cursor.execute(sql)
                    return cursor.fetchall()
        except pyodbc.Error:
            logger.error(f"Failed to execute query. SQL: {sql}", exc_info=True)
            return None
