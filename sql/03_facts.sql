USE f1_dwh;

CREATE TABLE IF NOT EXISTS fact_results (
  result_sk INT AUTO_INCREMENT PRIMARY KEY,
  race_sk INT,
  driver_sk INT,
  constructor_sk INT,
  status_sk INT NULL,
  grid_position INT NULL,
  finish_position INT NULL,
  position_text VARCHAR(8),
  position_order INT NULL,
  points FLOAT NULL,
  laps INT NULL,
  race_time_ms BIGINT NULL,
  fastest_lap INT NULL,
  fastest_lap_time_ms INT NULL,
  gained_positions INT NULL,
  FOREIGN KEY (race_sk) REFERENCES dim_race(race_sk),
  FOREIGN KEY (driver_sk) REFERENCES dim_driver(driver_sk),
  FOREIGN KEY (constructor_sk) REFERENCES dim_constructor(constructor_sk),
  FOREIGN KEY (status_sk) REFERENCES dim_status(status_sk),
  INDEX idx_fr_race (race_sk),
  INDEX idx_fr_driver (driver_sk),
  INDEX idx_fr_constructor (constructor_sk)
);

CREATE TABLE IF NOT EXISTS fact_qualifying (
  qualify_sk INT AUTO_INCREMENT PRIMARY KEY,
  race_sk INT,
  driver_sk INT,
  constructor_sk INT,
  q1_ms INT NULL,
  q2_ms INT NULL,
  q3_ms INT NULL,
  best_qual_ms INT NULL,
  qual_position INT NULL,
  FOREIGN KEY (race_sk) REFERENCES dim_race(race_sk),
  FOREIGN KEY (driver_sk) REFERENCES dim_driver(driver_sk),
  FOREIGN KEY (constructor_sk) REFERENCES dim_constructor(constructor_sk),
  INDEX idx_fq_race (race_sk),
  INDEX idx_fq_driver (driver_sk)
);

CREATE TABLE IF NOT EXISTS fact_pitstops (
  pitstop_sk INT AUTO_INCREMENT PRIMARY KEY,
  race_sk INT,
  driver_sk INT,
  constructor_sk INT,
  stop_number INT,
  lap INT,
  duration_ms INT NULL,
  pit_time_str VARCHAR(16) NULL,
  FOREIGN KEY (race_sk) REFERENCES dim_race(race_sk),
  FOREIGN KEY (driver_sk) REFERENCES dim_driver(driver_sk),
  FOREIGN KEY (constructor_sk) REFERENCES dim_constructor(constructor_sk),
  INDEX idx_fp_race (race_sk),
  INDEX idx_fp_driver (driver_sk)
);
