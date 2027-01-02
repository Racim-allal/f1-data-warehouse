from pathlib import Path
from etl.common.db import execute, fetchall, load_env, get_connection

ROOT = Path(__file__).resolve().parents[2]  
SQL_DIR = ROOT / "sql"


def run_file(path: Path, db: str | None):
    sql_text = path.read_text(encoding="utf-8")
    for stmt in [s.strip() for s in sql_text.split(";") if s.strip()]:
        execute(stmt, db_override=db) if db else execute(stmt)


def truncate_tables(db: str, tables_in_order: list[str]):
    """TRUNCATE dans UNE SEULE connexion, FK OFF pendant l'opération."""
    conn = get_connection(db)
    try:
        with conn.cursor() as cur:
            cur.execute("SET FOREIGN_KEY_CHECKS=0")
            for t in tables_in_order:
                cur.execute(f"TRUNCATE TABLE {t}")
            cur.execute("SET FOREIGN_KEY_CHECKS=1")
        conn.commit()
    finally:
        conn.close()


def build_dimensions():
    run_file(SQL_DIR / "02_dimensions.sql", db="f1_dwh")

    truncate_tables("f1_dwh", ["dim_race", "dim_driver", "dim_constructor", "dim_status", "dim_time", "dim_circuit"])

    execute("""
        INSERT INTO dim_driver (driver_id, driver_ref, driver_number, code, forename, surname, dob, nationality)
        SELECT d.driverId, d.driverRef, d.number, d.code, d.forename, d.surname, d.dob, d.nationality
        FROM f1_staging.drivers d
    """, db_override="f1_dwh")

    execute("""
        INSERT INTO dim_constructor (constructor_id, constructor_ref, name, nationality)
        SELECT c.constructorId, c.constructorRef, c.name, c.nationality
        FROM f1_staging.constructors c
    """, db_override="f1_dwh")

    execute("""
        INSERT INTO dim_circuit (circuit_id, name, location, country, lat, lng, alt, url)
        SELECT c.circuitId, c.name, c.location, c.country, c.lat, c.lng, c.alt, c.url
        FROM f1_staging.circuits c
    """, db_override="f1_dwh")

    execute("""
        INSERT INTO dim_status (status_id, status)
        SELECT s.statusId, s.status
        FROM f1_staging.status s
    """, db_override="f1_dwh")

    # La table staging est déjà typée (INT, DATE) : pas besoin de reconvertir ici.
    execute("""
        INSERT INTO dim_race (race_id, year, round, circuit_sk, name, race_date, race_time, url)
        SELECT r.raceId, r.year, r.round, dc.circuit_sk, r.name, r.`date`, r.`time`, r.url
        FROM f1_staging.races r
        LEFT JOIN f1_dwh.dim_circuit dc ON dc.circuit_id = r.circuitId
    """, db_override="f1_dwh")

    execute("""
        INSERT INTO dim_time (full_date, year, month, day, quarter, week, weekday)
        SELECT DISTINCT race_date, YEAR(race_date), MONTH(race_date), DAY(race_date),
               QUARTER(race_date), WEEK(race_date, 3), WEEKDAY(race_date)
        FROM f1_dwh.dim_race
        WHERE race_date IS NOT NULL
    """, db_override="f1_dwh")


def build_facts():
    run_file(SQL_DIR / "03_facts.sql", db="f1_dwh")

    truncate_tables("f1_dwh", ["fact_results", "fact_qualifying", "fact_pitstops"])

    qtime_ms = """
    CASE
      WHEN x IS NULL OR x = '' THEN NULL
      ELSE
        (CAST(SUBSTRING_INDEX(x, ':', 1) AS UNSIGNED) * 60000) +
        (CAST(SUBSTRING_INDEX(SUBSTRING_INDEX(x, ':', -1), '.', 1) AS UNSIGNED) * 1000) +
        (CAST(SUBSTRING_INDEX(x, '.', -1) AS UNSIGNED))
    END
    """

    execute(f"""
        INSERT INTO fact_results
        (race_sk, driver_sk, constructor_sk, status_sk, grid_position, finish_position, position_text,
         position_order, points, laps, race_time_ms, fastest_lap, fastest_lap_time_ms, gained_positions)
        SELECT
            dr.race_sk,
            dd.driver_sk,
            dc.constructor_sk,
            ds.status_sk,
            r.grid,
            r.position,
            r.positionText,
            r.positionOrder,
            r.points,
            r.laps,
            r.milliseconds,
            r.fastestLap,
            {qtime_ms.replace('x','r.fastestLapTime')},
            CASE
              WHEN r.position IS NULL OR r.grid IS NULL THEN NULL
              ELSE (r.grid - r.position)
            END AS gained_positions
        FROM f1_staging.results r
        JOIN f1_dwh.dim_race        dr ON dr.race_id        = CAST(r.raceId        AS UNSIGNED)
        JOIN f1_dwh.dim_driver      dd ON dd.driver_id      = CAST(r.driverId      AS UNSIGNED)
        JOIN f1_dwh.dim_constructor dc ON dc.constructor_id = CAST(r.constructorId AS UNSIGNED)
        LEFT JOIN f1_dwh.dim_status ds ON ds.status_id      = CAST(r.statusId      AS UNSIGNED)
    """, db_override="f1_dwh")

    execute(f"""
        INSERT INTO fact_qualifying
        (race_sk, driver_sk, constructor_sk, q1_ms, q2_ms, q3_ms, best_qual_ms, qual_position)
        SELECT
            dr.race_sk,
            dd.driver_sk,
            dc.constructor_sk,
            {qtime_ms.replace('x','q.Q1')},
            {qtime_ms.replace('x','q.Q2')},
            {qtime_ms.replace('x','q.Q3')},
            NULLIF(LEAST(
              COALESCE({qtime_ms.replace('x','q.Q1')}, 999999999),
              COALESCE({qtime_ms.replace('x','q.Q2')}, 999999999),
              COALESCE({qtime_ms.replace('x','q.Q3')}, 999999999)
            ), 999999999),
            q.position
        FROM f1_staging.qualifying q
        JOIN f1_dwh.dim_race        dr ON dr.race_id        = CAST(q.raceId        AS UNSIGNED)
        JOIN f1_dwh.dim_driver      dd ON dd.driver_id      = CAST(q.driverId      AS UNSIGNED)
        JOIN f1_dwh.dim_constructor dc ON dc.constructor_id = CAST(q.constructorId AS UNSIGNED)
    """, db_override="f1_dwh")

    execute("""
        INSERT INTO fact_pitstops
        (race_sk, driver_sk, constructor_sk, stop_number, lap, duration_ms, pit_time_str)
        SELECT
            dr.race_sk,
            dd.driver_sk,
            dc.constructor_sk,
            p.stop,
            p.lap,
            p.milliseconds,
            p.`time`
        FROM f1_staging.pit_stops p
        JOIN f1_dwh.dim_race   dr ON dr.race_id   = CAST(p.raceId   AS UNSIGNED)
        JOIN f1_dwh.dim_driver dd ON dd.driver_id = CAST(p.driverId AS UNSIGNED)
        LEFT JOIN f1_staging.results r
               ON CAST(r.raceId   AS UNSIGNED) = CAST(p.raceId   AS UNSIGNED)
              AND CAST(r.driverId AS UNSIGNED) = CAST(p.driverId AS UNSIGNED)
        LEFT JOIN f1_dwh.dim_constructor dc
               ON dc.constructor_id = CAST(r.constructorId AS UNSIGNED)
    """, db_override="f1_dwh")


def main():
    load_env()

    build_dimensions()

    n_race = fetchall("SELECT COUNT(*) n FROM f1_dwh.dim_race", db_override="f1_dwh")[0]["n"]
    n_race_date = fetchall("SELECT COUNT(*) n FROM f1_dwh.dim_race WHERE race_date IS NOT NULL", db_override="f1_dwh")[0]["n"]
    n_time = fetchall("SELECT COUNT(*) n FROM f1_dwh.dim_time", db_override="f1_dwh")[0]["n"]
    print(f"counts after dims -> dim_race={n_race}, race_date_not_null={n_race_date}, dim_time={n_time}")

    build_facts()

    m_results = fetchall("""
        SELECT COUNT(*) n
        FROM f1_staging.results r
        JOIN f1_dwh.dim_race dr ON dr.race_id = CAST(r.raceId AS UNSIGNED)
    """, db_override="f1_dwh")[0]["n"]
    m_qual = fetchall("""
        SELECT COUNT(*) n
        FROM f1_staging.qualifying q
        JOIN f1_dwh.dim_race dr ON dr.race_id = CAST(q.raceId AS UNSIGNED)
    """, db_override="f1_dwh")[0]["n"]
    m_pit = fetchall("""
        SELECT COUNT(*) n
        FROM f1_staging.pit_stops p
        JOIN f1_dwh.dim_race dr ON dr.race_id = CAST(p.raceId AS UNSIGNED)
    """, db_override="f1_dwh")[0]["n"]
    print(f"matches -> results={m_results}, qualifying={m_qual}, pitstops={m_pit}")

    for t in ["dim_driver","dim_constructor","dim_circuit","dim_status","dim_time","dim_race",
              "fact_results","fact_qualifying","fact_pitstops"]:
        rows = fetchall(f"SELECT COUNT(*) AS n FROM {t}", db_override="f1_dwh")
        print(f"{t}: {rows[0]['n']} lignes")


if __name__ == "__main__":
    main()
