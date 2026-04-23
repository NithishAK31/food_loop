-- Schema for FoodLoop MySQL database

-- Drop tables if they exist (careful when running in production)
DROP TABLE IF EXISTS assignments;
DROP TABLE IF EXISTS requests;
DROP TABLE IF EXISTS foods;
DROP TABLE IF EXISTS users;

-- Create table for users
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    email VARCHAR(120) NOT NULL UNIQUE,
    hashed_password VARCHAR(128) NOT NULL,
    role ENUM('donor','ngo','volunteer') NOT NULL,
    state VARCHAR(50) NOT NULL,
    district VARCHAR(50) NOT NULL,
    available BOOLEAN NOT NULL DEFAULT FALSE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_username (username),
    INDEX idx_email (email)
);

-- Create table for foods
CREATE TABLE foods (
    id INT AUTO_INCREMENT PRIMARY KEY,
    donor_id INT NOT NULL,
    description VARCHAR(255) NOT NULL,
    quantity VARCHAR(50) NOT NULL,
    expiry_date DATE NOT NULL,
    state VARCHAR(50) NOT NULL,
    district VARCHAR(50) NOT NULL,
    available BOOLEAN NOT NULL DEFAULT TRUE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (donor_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_donor (donor_id)
);

-- Create table for requests
CREATE TABLE requests (
    id INT AUTO_INCREMENT PRIMARY KEY,
    food_id INT NOT NULL,
    ngo_id INT NOT NULL,
    status ENUM('requested','accepted','rejected','cancelled','collected','delivered') NOT NULL DEFAULT 'requested',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (food_id) REFERENCES foods(id) ON DELETE CASCADE,
    FOREIGN KEY (ngo_id) REFERENCES users(id) ON DELETE CASCADE,
    UNIQUE KEY uniq_food_ngo (food_id, ngo_id),
    INDEX idx_food (food_id),
    INDEX idx_ngo (ngo_id)
);

-- Create table for volunteer assignments
CREATE TABLE assignments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    request_id INT NOT NULL,
    volunteer_id INT NOT NULL,
    status ENUM('assigned','collected','delivered') NOT NULL DEFAULT 'assigned',
    assigned_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    collected_at DATETIME NULL,
    delivered_at DATETIME NULL,
    FOREIGN KEY (request_id) REFERENCES requests(id) ON DELETE CASCADE,
    FOREIGN KEY (volunteer_id) REFERENCES users(id) ON DELETE CASCADE,
    UNIQUE KEY uniq_request (request_id),
    INDEX idx_volunteer (volunteer_id)
);