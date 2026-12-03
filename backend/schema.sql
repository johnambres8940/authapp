-- OPTIONAL. The API creates this table by itself on startup (SQLAlchemy create_all).
-- Use this file only if you want to create the table by hand (for example in a cloud SQL editor).
-- The DATABASE must exist first.

CREATE DATABASE IF NOT EXISTS authdb CHARACTER SET utf8mb4;
USE authdb;

CREATE TABLE IF NOT EXISTS users (
  id            INT NOT NULL AUTO_INCREMENT,
  username      VARCHAR(30)  NOT NULL,
  email         VARCHAR(190) NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE (username),
  UNIQUE (email)
) ENGINE=InnoDB;
