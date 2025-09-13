-- ==============================
-- Esquema modificado
-- ==============================

CREATE TABLE Users (
    id INT PRIMARY KEY,
    full_name VARCHAR(150),   -- cambiado name -> full_name
    email VARCHAR(150),
    phone VARCHAR(20)         -- nueva columna
);

CREATE TABLE Orders (
    order_id INT PRIMARY KEY,
    user_id INT,
    total DECIMAL(10,2),
    status VARCHAR(20) DEFAULT 'pending',  -- nueva columna
    FOREIGN KEY (user_id) REFERENCES Users(id)
);

CREATE TABLE Products (       -- nueva tabla
    product_id INT PRIMARY KEY,
    name VARCHAR(100),
    price DECIMAL(10,2)
);

-- Vista modificada (ahora incluye estado del pedido)
CREATE VIEW UserOrders AS
SELECT u.id, u.full_name, o.order_id, o.total, o.status
FROM Users u
JOIN Orders o ON u.id = o.user_id;

-- Procedimiento almacenado modificado
DELIMITER //
CREATE PROCEDURE GetUserOrders(IN userId INT)
BEGIN
    SELECT o.order_id, o.total, o.status
    FROM Orders o
    WHERE o.user_id = userId;
END //
DELIMITER ;

-- Nuevo procedimiento almacenado
DELIMITER //
CREATE PROCEDURE GetUserTotalOrders(IN userId INT)
BEGIN
    SELECT COUNT(*) AS total_orders, SUM(o.total) AS total_amount
    FROM Orders o
    WHERE o.user_id = userId;
END //
DELIMITER ;
