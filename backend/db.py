import mysql.connector
from config import MYSQL_DB, MYSQL_HOST, MYSQL_PASSWORD, MYSQL_USER


def get_connection():
    return mysql.connector.connect(
        host=MYSQL_HOST, user=MYSQL_USER, password=MYSQL_PASSWORD, database=MYSQL_DB
    )
