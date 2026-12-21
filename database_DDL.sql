CREATE DATABASE IF NOT EXISTS glowup_portfolio_v2
CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE glowup_portfolio_v2;


CREATE TABLE users(
 id INT AUTO_INCREMENT PRIMARY KEY,
 name VARCHAR(100) NOT NULL,
 email VARCHAR(190) NOT NULL UNIQUE,
 password_hash VARCHAR(255) NOT NULL,
 role ENUM('customer','admin') NOT NULL DEFAULT 'customer',
 phone VARCHAR(20) NULL,
 address VARCHAR(255) NULL,
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE categories(id INT AUTO_INCREMENT PRIMARY KEY,name VARCHAR(60) NOT NULL UNIQUE);
CREATE TABLE products(
 id INT AUTO_INCREMENT PRIMARY KEY,name VARCHAR(150) NOT NULL,category_id INT NOT NULL,
 description TEXT,image_url VARCHAR(500),active BOOLEAN NOT NULL DEFAULT TRUE,
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(category_id) REFERENCES categories(id)
);
CREATE TABLE product_variants(
 id INT AUTO_INCREMENT PRIMARY KEY,product_id INT NOT NULL,variant_name VARCHAR(100) NOT NULL,
 sku VARCHAR(80) NOT NULL UNIQUE,price DECIMAL(10,2) NOT NULL,active BOOLEAN NOT NULL DEFAULT TRUE,
 FOREIGN KEY(product_id) REFERENCES products(id),CHECK(price>0)
);
CREATE TABLE inventory_batches(
 id INT AUTO_INCREMENT PRIMARY KEY,variant_id INT NOT NULL,batch_number VARCHAR(100) NOT NULL,
 quantity INT NOT NULL,expiry_date DATE NOT NULL,created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(variant_id) REFERENCES product_variants(id),UNIQUE(variant_id,batch_number),CHECK(quantity>=0)
);
CREATE TABLE stock_movements(
 id INT AUTO_INCREMENT PRIMARY KEY,batch_id INT NOT NULL,movement_type ENUM('RECEIPT','SALE','ADJUSTMENT','RETURN') NOT NULL,
 quantity INT NOT NULL,reference VARCHAR(190),created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(batch_id) REFERENCES inventory_batches(id)
);
DELIMITER $$

CREATE TRIGGER validate_stock_movement
BEFORE INSERT ON stock_movements
FOR EACH ROW
BEGIN
    IF NEW.quantity = 0 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Stock movement quantity cannot be zero';
    END IF;

    IF NEW.movement_type = 'SALE' AND NEW.quantity >= 0 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'SALE quantity must be negative';
    END IF;

    IF NEW.movement_type IN ('RECEIPT', 'RETURN')
       AND NEW.quantity <= 0 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'RECEIPT and RETURN quantities must be positive';
    END IF;
END$$

CREATE TRIGGER validate_stock_movement_update
BEFORE UPDATE ON stock_movements
FOR EACH ROW
BEGIN
IF NEW.quantity = 0 THEN
    SIGNAL SQLSTATE '45000'
    SET MESSAGE_TEXT = 'Stock movement quantity cannot be zero';
END IF;
IF NEW.movement_type = 'SALE' AND NEW.quantity >= 0 THEN
    SIGNAL SQLSTATE '45000'
    SET MESSAGE_TEXT = 'SALE quantity must be negative';
END IF;
IF NEW.movement_type IN ('RECEIPT', 'RETURN')
   AND NEW.quantity <= 0 THEN
    SIGNAL SQLSTATE '45000'
    SET MESSAGE_TEXT = 'RECEIPT and RETURN quantities must be positive';
END IF;
END$$

DELIMITER ;

CREATE TABLE suppliers(id INT AUTO_INCREMENT PRIMARY KEY,name VARCHAR(150) NOT NULL,email VARCHAR(190),phone VARCHAR(40));
CREATE TABLE supplier_orders(
 id INT AUTO_INCREMENT PRIMARY KEY,supplier_id INT NOT NULL,status ENUM('PENDING','RECEIVED','CANCELLED') NOT NULL DEFAULT 'PENDING',
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,received_at DATETIME NULL,FOREIGN KEY(supplier_id) REFERENCES suppliers(id)
);
CREATE TABLE supplier_order_items(
 id INT AUTO_INCREMENT PRIMARY KEY,supplier_order_id INT NOT NULL,variant_id INT NOT NULL,
 quantity INT NOT NULL,unit_cost DECIMAL(10,2) NOT NULL,
 FOREIGN KEY(supplier_order_id) REFERENCES supplier_orders(id),FOREIGN KEY(variant_id) REFERENCES product_variants(id),
 CHECK(quantity>0),CHECK(unit_cost>=0)
);
CREATE TABLE promo_codes(
 id INT AUTO_INCREMENT PRIMARY KEY,code VARCHAR(40) NOT NULL UNIQUE,discount_percent DECIMAL(5,2) NOT NULL,
 start_date DATE NOT NULL,end_date DATE NOT NULL,usage_limit INT NULL,used_count INT NOT NULL DEFAULT 0,
 active BOOLEAN NOT NULL DEFAULT TRUE,CHECK(discount_percent>0 AND discount_percent<=100),
 CHECK(end_date>=start_date),CHECK(usage_limit IS NULL OR usage_limit>0)
);
CREATE TABLE orders(
 id INT AUTO_INCREMENT PRIMARY KEY,user_id INT NOT NULL,total DECIMAL(10,2) NOT NULL,discount DECIMAL(10,2) NOT NULL DEFAULT 0,
 address TEXT NOT NULL,status VARCHAR(40) NOT NULL DEFAULT 'Demo order placed',
 payment_method ENUM('COD','Simulated online') NOT NULL DEFAULT 'COD',
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,FOREIGN KEY(user_id) REFERENCES users(id),CHECK(total>=0),CHECK(discount>=0)
);
CREATE TABLE order_items(
 id INT AUTO_INCREMENT PRIMARY KEY,order_id INT NOT NULL,variant_id INT NOT NULL,quantity INT NOT NULL,
 unit_price DECIMAL(10,2) NOT NULL,FOREIGN KEY(order_id) REFERENCES orders(id),
 FOREIGN KEY(variant_id) REFERENCES product_variants(id),CHECK(quantity>0),CHECK(unit_price>0)
);
CREATE INDEX idx_batches_fefo ON inventory_batches(variant_id,expiry_date,quantity);
CREATE INDEX idx_orders_user_date ON orders(user_id,created_at);
