USE f1_staging;
DROP TABLE IF EXISTS results, qualifying, pit_stops, lap_times, status, races, drivers, constructors, circuits;


CREATE TABLE IF NOT EXISTS `circuits` (
  `circuitId` INT PRIMARY KEY,
  `circuitRef` VARCHAR(64),
  `name` VARCHAR(128),
  `location` VARCHAR(128),
  `country` VARCHAR(64),
  `lat` DECIMAL(9,6),
  `lng` DECIMAL(9,6),
  `alt` INT NULL,
  `url` VARCHAR(255)
);

CREATE TABLE IF NOT EXISTS `constructors` (
  `constructorId` INT PRIMARY KEY,
  `constructorRef` VARCHAR(64),
  `name` VARCHAR(128),
  `nationality` VARCHAR(64),
  `url` VARCHAR(255)
);

CREATE TABLE IF NOT EXISTS `drivers` (
  `driverId` INT PRIMARY KEY,
  `driverRef` VARCHAR(64),
  `number` INT NULL,
  `code` VARCHAR(8) NULL,
  `forename` VARCHAR(64),
  `surname` VARCHAR(64),
  `dob` DATE,
  `nationality` VARCHAR(64),
  `url` VARCHAR(255)
);

CREATE TABLE IF NOT EXISTS `races` (
  `raceId` INT PRIMARY KEY,
  `year` INT,
  `round` INT,
  `circuitId` INT,
  `name` VARCHAR(128),
  `date` DATE,
  `time` VARCHAR(16) NULL,
  `url` VARCHAR(255)
);

CREATE TABLE IF NOT EXISTS `results` (
  `resultId` INT PRIMARY KEY,
  `raceId` INT,
  `driverId` INT,
  `constructorId` INT,
  `number` INT NULL,
  `grid` INT,
  `position` INT NULL,
  `positionText` VARCHAR(8),
  `positionOrder` INT,
  `points` FLOAT,
  `laps` INT,
  `time` VARCHAR(32) NULL,
  `milliseconds` BIGINT NULL,
  `fastestLap` INT NULL,
  `rank` INT NULL,
  `fastestLapTime` VARCHAR(16) NULL,
  `fastestLapSpeed` VARCHAR(16) NULL,
  `statusId` INT
);

CREATE TABLE IF NOT EXISTS `qualifying` (
  `qualifyId` INT PRIMARY KEY,
  `raceId` INT,
  `driverId` INT,
  `constructorId` INT,
  `number` INT NULL,
  `position` INT NULL,
  `Q1` VARCHAR(16) NULL,
  `Q2` VARCHAR(16) NULL,
  `Q3` VARCHAR(16) NULL
);

CREATE TABLE IF NOT EXISTS `pit_stops` (
  `raceId` INT,
  `driverId` INT,
  `stop` INT,
  `lap` INT,
  `time` VARCHAR(16),
  `duration` VARCHAR(16),
  `milliseconds` INT NULL,
  PRIMARY KEY (`raceId`, `driverId`, `stop`)
);

CREATE TABLE IF NOT EXISTS `status` (
  `statusId` INT PRIMARY KEY,
  `status` VARCHAR(64)
);

CREATE TABLE IF NOT EXISTS `lap_times` (
  `raceId` INT,
  `driverId` INT,
  `lap` INT,
  `position` INT,
  `time` VARCHAR(16),
  `milliseconds` INT,
  PRIMARY KEY (`raceId`, `driverId`, `lap`)
);
