import os
from typing import Optional, Tuple, Any, List, Dict

import mysql.connector as mysql
from mysql.connector import Error
from dotenv import load_dotenv


def load_env() -> None:
    env_path = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),  
        "..",
        "config",
        ".env",
    )
    env_path = os.path.abspath(env_path)
    if os.path.exists(env_path):
        load_dotenv(env_path)


def get_db_config() -> Dict[str, Any]:
    load_env()
    return {
        "host": os.getenv("MYSQL_HOST", "localhost"),
        "port": int(os.getenv("MYSQL_PORT", "3306")),
        "database": os.getenv("MYSQL_DB", "f1_dwh"),
        "user": os.getenv("MYSQL_USER", "root"),
        "password": os.getenv("MYSQL_PASSWORD", ""),
        "autocommit": True,
    }


def get_connection(db_override: Optional[str] = None):
    cfg = get_db_config()
    if db_override:
        cfg["database"] = db_override
    try:
        conn = mysql.connect(
            host=cfg["host"],
            port=cfg["port"],
            user=cfg["user"],
            password=cfg["password"],
            database=cfg["database"],
            autocommit=cfg["autocommit"],
        )
        return conn
    except Error as e:
        raise RuntimeError(f"Erreur de connexion MySQL: {e}")



def get_server_connection():
    cfg = get_db_config()
    try:
        conn = mysql.connect(
            host=cfg["host"],
            port=cfg["port"],
            user=cfg["user"],
            password=cfg["password"],
            autocommit=cfg["autocommit"],
        )
        return conn
    except Error as e:
        raise RuntimeError(f"Erreur de connexion MySQL (serveur): {e}")


def execute(sql: str, params: Optional[Tuple[Any, ...]] = None, db_override: Optional[str] = None) -> None:
    conn = get_server_connection() if db_override is None else get_connection(db_override)
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params or ())
    finally:
        conn.close()


def fetchall(sql: str, params: Optional[Tuple[Any, ...]] = None, db_override: Optional[str] = None) -> List[Dict[str, Any]]:
    conn = get_server_connection() if db_override is None else get_connection(db_override)
    try:
        with conn.cursor(dictionary=True) as cur:
            cur.execute(sql, params or ())
            return cur.fetchall()
    finally:
        conn.close()
