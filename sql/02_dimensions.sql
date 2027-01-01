USE f1_dwh;

CREATE TABLE IF NOT EXISTS dim_driver (
  driver_sk INT AUTO_INCREMENT PRIMARY KEY,
  driver_id INT UNIQUE,
  driver_ref VARCHAR(64),
  driver_number INT NULL,
  code VARCHAR(8) NULL,
  forename VARCHAR(64),
  surname VARCHAR(64),
  dob DATE,
  nationality VARCHAR(64)
);

CREATE TABLE IF NOT EXISTS dim_constructor (
  constructor_sk INT AUTO_INCREMENT PRIMARY KEY,
  constructor_id INT UNIQUE,
  constructor_ref VARCHAR(64),
  name VARCHAR(128),
  nationality VARCHAR(64)
);

CREATE TABLE IF NOT EXISTS dim_circuit (
  circuit_sk INT AUTO_INCREMENT PRIMARY KEY,
  circuit_id INT UNIQUE,
  name VARCHAR(128),
  location VARCHAR(128),
  country VARCHAR(64),
  lat DECIMAL(9,6) NULL,
  lng DECIMAL(9,6) NULL,
  alt INT NULL,
  url VARCHAR(255)
);

CREATE TABLE IF NOT EXISTS dim_status (
  status_sk INT AUTO_INCREMENT PRIMARY KEY,
  status_id INT UNIQUE,
  status VARCHAR(64)
);

CREATE TABLE IF NOT EXISTS dim_time (
  time_sk INT AUTO_INCREMENT PRIMARY KEY,
  full_date DATE UNIQUE,
  year INT,
  month INT,
  day INT,
  quarter INT,
  week INT,
  weekday TINYINT
);

CREATE TABLE IF NOT EXISTS dim_race (
  race_sk INT AUTO_INCREMENT PRIMARY KEY,
  race_id INT UNIQUE,
  year INT,
  round INT,
  circuit_sk INT NULL,
  name VARCHAR(128),
  race_date DATE,
  race_time TIME NULL,
  url VARCHAR(255),
  FOREIGN KEY (circuit_sk) REFERENCES dim_circuit(circuit_sk)
);
