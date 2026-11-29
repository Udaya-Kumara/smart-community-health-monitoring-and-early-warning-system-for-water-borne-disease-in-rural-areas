-- ============================================================
-- GOVERNMENT HEALTH MONITORING PORTAL
-- Database Schema (Normalized to 3NF)
-- MCA Final Year Project
-- ============================================================

CREATE DATABASE IF NOT EXISTS health_monitoring_portal
    CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE health_monitoring_portal;

-- ------------------------------------------------------------
-- 1. ROLES  (lookup table -> avoids hardcoding role strings)
-- ------------------------------------------------------------
CREATE TABLE roles (
    role_id     INT AUTO_INCREMENT PRIMARY KEY,
    role_name   VARCHAR(50) NOT NULL UNIQUE,   -- Admin, District Officer, Health Worker, Viewer
    description VARCHAR(255)
) ENGINE=InnoDB;

-- ------------------------------------------------------------
-- 2. GEOGRAPHIC HIERARCHY: District -> Block -> Village
-- ------------------------------------------------------------
CREATE TABLE districts (
    district_id   INT AUTO_INCREMENT PRIMARY KEY,
    district_name VARCHAR(100) NOT NULL UNIQUE,
    state_name    VARCHAR(100) NOT NULL DEFAULT 'N/A',
    latitude      DECIMAL(10,6) DEFAULT NULL,
    longitude     DECIMAL(10,6) DEFAULT NULL,
    created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE blocks (
    block_id     INT AUTO_INCREMENT PRIMARY KEY,
    block_name   VARCHAR(100) NOT NULL,
    district_id  INT NOT NULL,
    created_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_block_district FOREIGN KEY (district_id)
        REFERENCES districts(district_id) ON DELETE CASCADE,
    UNIQUE KEY uq_block_district (block_name, district_id)
) ENGINE=InnoDB;

CREATE TABLE villages (
    village_id   INT AUTO_INCREMENT PRIMARY KEY,
    village_name VARCHAR(100) NOT NULL,
    block_id     INT NOT NULL,
    population   INT DEFAULT 0,
    latitude     DECIMAL(10,6) DEFAULT NULL,
    longitude    DECIMAL(10,6) DEFAULT NULL,
    created_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_village_block FOREIGN KEY (block_id)
        REFERENCES blocks(block_id) ON DELETE CASCADE,
    UNIQUE KEY uq_village_block (village_name, block_id),
    INDEX idx_village_block (block_id)
) ENGINE=InnoDB;

-- ------------------------------------------------------------
-- 3. USERS  (role-based, linked to a jurisdiction where relevant)
-- ------------------------------------------------------------
CREATE TABLE users (
    user_id        INT AUTO_INCREMENT PRIMARY KEY,
    full_name      VARCHAR(100) NOT NULL,
    username       VARCHAR(50) NOT NULL UNIQUE,
    email          VARCHAR(120) NOT NULL UNIQUE,
    password_hash  VARCHAR(255) NOT NULL,
    role_id        INT NOT NULL,
    district_id    INT DEFAULT NULL,   -- scope for District Officer
    village_id     INT DEFAULT NULL,   -- scope for Health Worker
    phone          VARCHAR(15),
    is_active      TINYINT(1) NOT NULL DEFAULT 1,
    last_login     DATETIME DEFAULT NULL,
    created_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_user_role FOREIGN KEY (role_id)
        REFERENCES roles(role_id) ON DELETE RESTRICT,
    CONSTRAINT fk_user_district FOREIGN KEY (district_id)
        REFERENCES districts(district_id) ON DELETE SET NULL,
    CONSTRAINT fk_user_village FOREIGN KEY (village_id)
        REFERENCES villages(village_id) ON DELETE SET NULL,
    INDEX idx_user_role (role_id),
    INDEX idx_user_username (username)
) ENGINE=InnoDB;

-- ------------------------------------------------------------
-- 4. DISEASE MASTER
-- ------------------------------------------------------------
CREATE TABLE disease_categories (
    category_id   INT AUTO_INCREMENT PRIMARY KEY,
    category_name VARCHAR(100) NOT NULL UNIQUE   -- Vector-borne, Water-borne, Respiratory, etc.
) ENGINE=InnoDB;

CREATE TABLE diseases (
    disease_id    INT AUTO_INCREMENT PRIMARY KEY,
    disease_name  VARCHAR(100) NOT NULL UNIQUE,
    category_id   INT NOT NULL,
    severity_level ENUM('Low','Medium','High','Critical') NOT NULL DEFAULT 'Low',
    is_notifiable TINYINT(1) NOT NULL DEFAULT 0,  -- must be reported to authorities
    CONSTRAINT fk_disease_category FOREIGN KEY (category_id)
        REFERENCES disease_categories(category_id) ON DELETE RESTRICT,
    INDEX idx_disease_category (category_id)
) ENGINE=InnoDB;

-- ------------------------------------------------------------
-- 5. DISEASE CASE RECORDS (core transactional table)
-- ------------------------------------------------------------
CREATE TABLE disease_records (
    record_id       INT AUTO_INCREMENT PRIMARY KEY,
    disease_id      INT NOT NULL,
    village_id      INT NOT NULL,
    reported_by     INT NOT NULL,               -- FK to users
    patient_name    VARCHAR(100) NOT NULL,
    patient_age     TINYINT UNSIGNED NOT NULL,
    patient_gender  ENUM('Male','Female','Other') NOT NULL,
    case_status     ENUM('Suspected','Confirmed','Recovered','Deceased') NOT NULL DEFAULT 'Suspected',
    case_date       DATE NOT NULL,
    remarks         VARCHAR(500),
    verified_by     INT DEFAULT NULL,           -- district officer who verified
    verified_at     DATETIME DEFAULT NULL,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_record_disease FOREIGN KEY (disease_id)
        REFERENCES diseases(disease_id) ON DELETE RESTRICT,
    CONSTRAINT fk_record_village FOREIGN KEY (village_id)
        REFERENCES villages(village_id) ON DELETE RESTRICT,
    CONSTRAINT fk_record_reporter FOREIGN KEY (reported_by)
        REFERENCES users(user_id) ON DELETE RESTRICT,
    CONSTRAINT fk_record_verifier FOREIGN KEY (verified_by)
        REFERENCES users(user_id) ON DELETE SET NULL,
    CONSTRAINT chk_patient_age CHECK (patient_age BETWEEN 0 AND 120),
    INDEX idx_record_village (village_id),
    INDEX idx_record_disease (disease_id),
    INDEX idx_record_date (case_date),
    INDEX idx_record_status (case_status)
) ENGINE=InnoDB;

-- ------------------------------------------------------------
-- 6. AUDIT LOG  (tracks key actions for accountability)
-- ------------------------------------------------------------
CREATE TABLE audit_logs (
    log_id       INT AUTO_INCREMENT PRIMARY KEY,
    user_id      INT DEFAULT NULL,
    action       VARCHAR(100) NOT NULL,      -- e.g. 'LOGIN', 'CREATE_RECORD', 'DELETE_USER'
    table_name   VARCHAR(50),
    record_id    INT DEFAULT NULL,
    details      VARCHAR(500),
    ip_address   VARCHAR(45),
    created_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_log_user FOREIGN KEY (user_id)
        REFERENCES users(user_id) ON DELETE SET NULL,
    INDEX idx_log_user (user_id),
    INDEX idx_log_created (created_at)
) ENGINE=InnoDB;

-- ------------------------------------------------------------
-- 7. SESSIONS (optional server-side session tracking table)
-- ------------------------------------------------------------
CREATE TABLE user_sessions (
    session_id   VARCHAR(64) PRIMARY KEY,
    user_id      INT NOT NULL,
    ip_address   VARCHAR(45),
    user_agent   VARCHAR(255),
    created_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at   DATETIME NOT NULL,
    CONSTRAINT fk_session_user FOREIGN KEY (user_id)
        REFERENCES users(user_id) ON DELETE CASCADE,
    INDEX idx_session_user (user_id)
) ENGINE=InnoDB;
