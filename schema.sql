-- =====================================================================
-- TN Smart Stay – Tamil Nadu PG & Property Platform
-- MySQL 8.0+ Relational Database Schema
-- =====================================================================

CREATE DATABASE IF NOT EXISTS tn_smart_stay
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE tn_smart_stay;

SET FOREIGN_KEY_CHECKS = 0;

CREATE TABLE IF NOT EXISTS roles (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(40) NOT NULL UNIQUE,
    description VARCHAR(255)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    role_id INT NOT NULL,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(160) NOT NULL UNIQUE,
    phone VARCHAR(20),
    password_hash VARCHAR(255) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_users_email (email),
    INDEX idx_users_role (role_id),
    CONSTRAINT fk_users_role FOREIGN KEY (role_id) REFERENCES roles(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS districts (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(80) NOT NULL UNIQUE,
    slug VARCHAR(100) NOT NULL UNIQUE,
    region VARCHAR(60) NOT NULL,
    tagline VARCHAR(180),
    description TEXT,
    cover_image VARCHAR(255),
    latitude DECIMAL(9,6) NOT NULL,
    longitude DECIMAL(9,6) NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_districts_name (name),
    INDEX idx_districts_slug (slug)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS areas (
    id INT AUTO_INCREMENT PRIMARY KEY,
    district_id INT NOT NULL,
    name VARCHAR(120) NOT NULL,
    pincode VARCHAR(10),
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_district_area (district_id, name),
    INDEX idx_areas_district (district_id),
    INDEX idx_areas_name (name),
    CONSTRAINT fk_areas_district FOREIGN KEY (district_id) REFERENCES districts(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS pg_owners (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL UNIQUE,
    business_name VARCHAR(160) NOT NULL,
    contact_phone VARCHAR(20) NOT NULL,
    address VARCHAR(255),
    id_proof_note VARCHAR(120),
    verification_status VARCHAR(30) NOT NULL DEFAULT 'Pending Verification',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_pg_owners_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS pg_accommodations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    owner_id INT NOT NULL,
    district_id INT NOT NULL,
    area_id INT NOT NULL,
    name VARCHAR(180) NOT NULL,
    slug VARCHAR(220) NOT NULL UNIQUE,
    category VARCHAR(30) NOT NULL, -- "Men's", "Women's", "Co-Living"
    policy_notes VARCHAR(255),
    full_address VARCHAR(300) NOT NULL,
    latitude DECIMAL(9,6),
    longitude DECIMAL(9,6),
    min_rent INT NOT NULL,
    max_rent INT NOT NULL,
    security_deposit INT NOT NULL DEFAULT 0,
    food_available BOOLEAN NOT NULL DEFAULT TRUE,
    food_details VARCHAR(255),
    ac_available BOOLEAN NOT NULL DEFAULT FALSE,
    furnished_status VARCHAR(40) NOT NULL DEFAULT 'Furnished',
    description TEXT,
    rules TEXT,
    security_details VARCHAR(255),
    verification_status VARCHAR(30) NOT NULL DEFAULT 'Pending Verification',
    is_sample BOOLEAN NOT NULL DEFAULT FALSE,
    is_featured BOOLEAN NOT NULL DEFAULT FALSE,
    last_availability_update DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_pg_district (district_id),
    INDEX idx_pg_area (area_id),
    INDEX idx_pg_category (category),
    INDEX idx_pg_min_rent (min_rent),
    INDEX idx_pg_verification (verification_status),
    INDEX idx_pg_owner (owner_id),
    CONSTRAINT fk_pg_owner FOREIGN KEY (owner_id) REFERENCES pg_owners(id) ON DELETE CASCADE,
    CONSTRAINT fk_pg_district FOREIGN KEY (district_id) REFERENCES districts(id),
    CONSTRAINT fk_pg_area FOREIGN KEY (area_id) REFERENCES areas(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS pg_images (
    id INT AUTO_INCREMENT PRIMARY KEY,
    pg_id INT NOT NULL,
    image_path VARCHAR(255) NOT NULL,
    image_type VARCHAR(30) NOT NULL DEFAULT 'other',
    caption VARCHAR(160),
    is_primary BOOLEAN NOT NULL DEFAULT FALSE,
    sort_order INT NOT NULL DEFAULT 0,
    uploaded_by_id INT,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_pg_images_pg (pg_id),
    CONSTRAINT fk_pg_images_pg FOREIGN KEY (pg_id) REFERENCES pg_accommodations(id) ON DELETE CASCADE,
    CONSTRAINT fk_pg_images_uploader FOREIGN KEY (uploaded_by_id) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS rooms (
    id INT AUTO_INCREMENT PRIMARY KEY,
    pg_id INT NOT NULL,
    room_type VARCHAR(40) NOT NULL, -- Single, Double, Triple, Four Sharing
    sharing_count INT NOT NULL,
    monthly_rent INT NOT NULL,
    is_ac BOOLEAN NOT NULL DEFAULT FALSE,
    attached_bathroom BOOLEAN NOT NULL DEFAULT TRUE,
    total_beds INT NOT NULL,
    occupied_beds INT NOT NULL DEFAULT 0,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_rooms_pg (pg_id),
    INDEX idx_rooms_type (room_type),
    INDEX idx_rooms_rent (monthly_rent),
    CONSTRAINT fk_rooms_pg FOREIGN KEY (pg_id) REFERENCES pg_accommodations(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS facilities (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(80) NOT NULL UNIQUE,
    icon_class VARCHAR(60) NOT NULL DEFAULT 'bi-check-circle',
    category VARCHAR(40) NOT NULL DEFAULT 'General'
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS pg_facilities (
    pg_id INT NOT NULL,
    facility_id INT NOT NULL,
    PRIMARY KEY (pg_id, facility_id),
    CONSTRAINT fk_pgf_pg FOREIGN KEY (pg_id) REFERENCES pg_accommodations(id) ON DELETE CASCADE,
    CONSTRAINT fk_pgf_facility FOREIGN KEY (facility_id) REFERENCES facilities(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS availability (
    id INT AUTO_INCREMENT PRIMARY KEY,
    room_id INT NOT NULL UNIQUE,
    total_beds INT NOT NULL,
    available_beds INT NOT NULL,
    last_updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_by_id INT,
    INDEX idx_availability_beds (available_beds),
    CONSTRAINT fk_avail_room FOREIGN KEY (room_id) REFERENCES rooms(id) ON DELETE CASCADE,
    CONSTRAINT fk_avail_user FOREIGN KEY (updated_by_id) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS allotment_requests (
    id INT AUTO_INCREMENT PRIMARY KEY,
    request_code VARCHAR(30) NOT NULL UNIQUE,
    user_id INT NOT NULL,
    pg_id INT NOT NULL,
    room_id INT NOT NULL,
    move_in_date DATE NOT NULL,
    duration_months INT NOT NULL DEFAULT 6,
    message TEXT,
    status VARCHAR(25) NOT NULL DEFAULT 'Pending', -- Pending, Approved, Rejected, Cancelled
    decision_note VARCHAR(255),
    decided_by_id INT,
    decided_at DATETIME,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_allot_user (user_id),
    INDEX idx_allot_pg (pg_id),
    INDEX idx_allot_room (room_id),
    INDEX idx_allot_status (status),
    CONSTRAINT fk_allot_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_allot_pg FOREIGN KEY (pg_id) REFERENCES pg_accommodations(id) ON DELETE CASCADE,
    CONSTRAINT fk_allot_room FOREIGN KEY (room_id) REFERENCES rooms(id) ON DELETE CASCADE,
    CONSTRAINT fk_allot_decider FOREIGN KEY (decided_by_id) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS house_price_predictions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    district_id INT NOT NULL,
    locality VARCHAR(120) NOT NULL,
    property_type VARCHAR(60) NOT NULL,
    builtup_area INT NOT NULL,
    bedrooms INT NOT NULL,
    bathrooms INT NOT NULL,
    property_age INT NOT NULL,
    parking VARCHAR(20) NOT NULL,
    furnishing VARCHAR(40) NOT NULL,
    model_used VARCHAR(60) NOT NULL,
    predicted_price DECIMAL(14,2) NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_hpp_user (user_id),
    INDEX idx_hpp_district (district_id),
    CONSTRAINT fk_hpp_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL,
    CONSTRAINT fk_hpp_district FOREIGN KEY (district_id) REFERENCES districts(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS pg_rent_predictions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    district_id INT NOT NULL,
    locality VARCHAR(120) NOT NULL,
    pg_category VARCHAR(30) NOT NULL,
    room_type VARCHAR(40) NOT NULL,
    sharing_count INT NOT NULL,
    is_ac BOOLEAN NOT NULL DEFAULT FALSE,
    food_available BOOLEAN NOT NULL DEFAULT TRUE,
    attached_bathroom BOOLEAN NOT NULL DEFAULT TRUE,
    wifi BOOLEAN NOT NULL DEFAULT TRUE,
    laundry BOOLEAN NOT NULL DEFAULT FALSE,
    furnishing VARCHAR(40) NOT NULL,
    parking BOOLEAN NOT NULL DEFAULT FALSE,
    distance_km DECIMAL(5,2) NOT NULL DEFAULT 2.00,
    model_used VARCHAR(60) NOT NULL,
    predicted_rent DECIMAL(10,2) NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_prp_user (user_id),
    INDEX idx_prp_district (district_id),
    CONSTRAINT fk_prp_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL,
    CONSTRAINT fk_prp_district FOREIGN KEY (district_id) REFERENCES districts(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS reviews (
    id INT AUTO_INCREMENT PRIMARY KEY,
    pg_id INT NOT NULL,
    user_id INT,
    reviewer_name VARCHAR(120) NOT NULL,
    rating INT NOT NULL,
    comment TEXT NOT NULL,
    is_sample BOOLEAN NOT NULL DEFAULT FALSE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_reviews_pg (pg_id),
    CONSTRAINT fk_reviews_pg FOREIGN KEY (pg_id) REFERENCES pg_accommodations(id) ON DELETE CASCADE,
    CONSTRAINT fk_reviews_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS notifications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    title VARCHAR(140) NOT NULL,
    message VARCHAR(400) NOT NULL,
    category VARCHAR(30) NOT NULL DEFAULT 'info',
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    link VARCHAR(255),
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_notif_user (user_id),
    INDEX idx_notif_read (is_read),
    CONSTRAINT fk_notif_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS enquiries (
    id INT AUTO_INCREMENT PRIMARY KEY,
    pg_id INT,
    user_id INT,
    name VARCHAR(120) NOT NULL,
    email VARCHAR(160) NOT NULL,
    phone VARCHAR(20),
    subject VARCHAR(160) NOT NULL,
    message TEXT NOT NULL,
    status VARCHAR(25) NOT NULL DEFAULT 'New',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_enq_pg (pg_id),
    INDEX idx_enq_status (status),
    CONSTRAINT fk_enq_pg FOREIGN KEY (pg_id) REFERENCES pg_accommodations(id) ON DELETE SET NULL,
    CONSTRAINT fk_enq_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB;

SET FOREIGN_KEY_CHECKS = 1;
