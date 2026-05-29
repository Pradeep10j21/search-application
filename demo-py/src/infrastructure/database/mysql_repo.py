from typing import List, Optional
import mysql.connector
from src.domain.entities import ToyProduct
from src.domain.repositories import IToyRepository, IUnitOfWork
from src.infrastructure.database.connection import MySQLConnectionProvider

class MySQLToyRepository(IToyRepository):
    def __init__(self, connection):
        self._conn = connection

    def save(self, product: ToyProduct) -> None:
        cursor = self._conn.cursor()
        query = """
        INSERT INTO toys (id, name, description, category, price, age_range, rating, tags)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
            name = VALUES(name),
            description = VALUES(description),
            category = VALUES(category),
            price = VALUES(price),
            age_range = VALUES(age_range),
            rating = VALUES(rating),
            tags = VALUES(tags)
        """
        tags_str = ",".join(product.tags)
        cursor.execute(query, (
            product.id,
            product.name,
            product.description,
            product.category,
            product.price,
            product.age_range,
            product.rating,
            tags_str
        ))
        cursor.close()

    def find_by_id(self, product_id: str) -> Optional[ToyProduct]:
        cursor = self._conn.cursor(dictionary=True)
        query = "SELECT * FROM toys WHERE id = %s"
        cursor.execute(query, (product_id,))
        row = cursor.fetchone()
        cursor.close()
        
        if not row:
            return None
        return ToyProduct.from_dict(row)

    def search_by_keywords(self, tokens: List[str]) -> List[ToyProduct]:
        if not tokens:
            return []
        
        cursor = self._conn.cursor(dictionary=True)
        results = {}
        
        fts_query = " ".join(tokens)
        query = """
        SELECT *, MATCH(name, description) AGAINST (%s IN NATURAL LANGUAGE MODE) AS fts_score
        FROM toys
        WHERE MATCH(name, description) AGAINST (%s IN NATURAL LANGUAGE MODE)
        ORDER BY fts_score DESC
        LIMIT 100
        """
        try:
            cursor.execute(query, (fts_query, fts_query))
            rows = cursor.fetchall()
            for row in rows:
                prod = ToyProduct.from_dict(row)
                results[prod.id] = prod
        except mysql.connector.Error:
            pass

        like_clauses = []
        like_params = []
        for token in tokens:
            if len(token) >= 2:
                like_clauses.append("(name LIKE %s OR description LIKE %s OR tags LIKE %s)")
                like_params.extend([f"%{token}%", f"%{token}%", f"%{token}%"])
                
        if like_clauses:
            and_query = f"""
            SELECT * FROM toys
            WHERE {" AND ".join(like_clauses)}
            LIMIT 150
            """
            try:
                cursor.execute(and_query, tuple(like_params))
                rows = cursor.fetchall()
                for row in rows:
                    prod = ToyProduct.from_dict(row)
                    if prod.id not in results:
                        results[prod.id] = prod
            except mysql.connector.Error:
                pass

            or_query = f"""
            SELECT * FROM toys
            WHERE {" OR ".join(like_clauses)}
            LIMIT 150
            """
            try:
                cursor.execute(or_query, tuple(like_params))
                rows = cursor.fetchall()
                for row in rows:
                    prod = ToyProduct.from_dict(row)
                    if prod.id not in results:
                        results[prod.id] = prod
            except mysql.connector.Error:
                pass
                
        cursor.close()
        return list(results.values())

    def get_all(self) -> List[ToyProduct]:
        cursor = self._conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM toys")
        rows = cursor.fetchall()
        cursor.close()
        return [ToyProduct.from_dict(row) for row in rows]

    def save_all(self, products: List[ToyProduct]) -> None:
        cursor = self._conn.cursor()
        query = """
        INSERT INTO toys (id, name, description, category, price, age_range, rating, tags)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
            name = VALUES(name),
            description = VALUES(description),
            category = VALUES(category),
            price = VALUES(price),
            age_range = VALUES(age_range),
            rating = VALUES(rating),
            tags = VALUES(tags)
        """
        
        batch_data = []
        for prod in products:
            tags_str = ",".join(prod.tags)
            batch_data.append((
                prod.id,
                prod.name,
                prod.description,
                prod.category,
                prod.price,
                prod.age_range,
                prod.rating,
                tags_str
            ))
            
        cursor.executemany(query, batch_data)
        cursor.close()

    def clear_all(self) -> None:
        cursor = self._conn.cursor()
        cursor.execute("TRUNCATE TABLE toys")
        cursor.close()

class MySQLUnitOfWork(IUnitOfWork):
    def __init__(self, connection_provider: MySQLConnectionProvider):
        self._provider = connection_provider
        self._conn = None
        self.toys = None

    def __enter__(self) -> "MySQLUnitOfWork":
        self._conn = self._provider.get_connection()
        self._conn.start_transaction()
        self.toys = MySQLToyRepository(self._conn)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        try:
            if exc_type is not None:
                self.rollback()
            else:
                self.commit()
        except mysql.connector.Error as err:
            self.rollback()
            raise err
        finally:
            if self._conn:
                self._conn.close()
                self._conn = None
                self.toys = None

    def commit(self) -> None:
        if self._conn:
            self._conn.commit()

    def rollback(self) -> None:
        if self._conn:
            self._conn.rollback()
