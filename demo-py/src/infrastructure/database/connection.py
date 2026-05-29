import os
import mysql.connector
from mysql.connector import pooling
from dotenv import load_dotenv

load_dotenv()

class MySQLConnectionProvider:
    def __init__(self):
        self.host = os.getenv("DB_HOST")
        self.user = os.getenv("DB_USER")
        self.password = os.getenv("DB_PASSWORD")
        self.database = os.getenv("DB_NAME")
        self.connection_pool = None

    def initialize_database(self) -> None:
        try:
            conn = mysql.connector.connect(
                host=self.host,
                user=self.user,
                password=self.password
            )
            cursor = conn.cursor()
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {self.database} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
            conn.commit()
            cursor.close()
            conn.close()
        except mysql.connector.Error as err:
            raise err

        try:
            conn = mysql.connector.connect(
                host=self.host,
                user=self.user,
                password=self.password,
                database=self.database
            )
            cursor = conn.cursor()

            create_table_query = """
            CREATE TABLE IF NOT EXISTS toys (
                id VARCHAR(36) PRIMARY KEY,
                name VARCHAR(255) NOT NULL,
                description TEXT NOT NULL,
                category VARCHAR(100) NOT NULL,
                price DECIMAL(10, 2) NOT NULL,
                age_range VARCHAR(50) NOT NULL,
                rating DECIMAL(3, 2) NOT NULL,
                tags TEXT NOT NULL
            ) ENGINE=InnoDB;
            """
            cursor.execute(create_table_query)
            
            cursor.execute("""
                SELECT INDEX_NAME 
                FROM INFORMATION_SCHEMA.STATISTICS 
                WHERE TABLE_SCHEMA = %s AND TABLE_NAME = 'toys' AND INDEX_NAME = 'ft_name_desc'
            """, (self.database,))
            
            rows = cursor.fetchall()
            if not rows:
                cursor.execute("ALTER TABLE toys ADD FULLTEXT INDEX ft_name_desc (name, description)")
                conn.commit()
            
            cursor.close()
            conn.close()
            
        except mysql.connector.Error as err:
            raise err

        try:
            self.connection_pool = pooling.MySQLConnectionPool(
                pool_name="toy_store_pool",
                pool_size=5,
                host=self.host,
                user=self.user,
                password=self.password,
                database=self.database
            )
        except mysql.connector.Error as err:
            raise err

    def get_connection(self):
        if not self.connection_pool:
            self.initialize_database()
        return self.connection_pool.get_connection()
