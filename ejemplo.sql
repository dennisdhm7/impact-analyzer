-- ==============================
-- Esquema actual
-- ==============================

CREATE TABLE Users (
    id INT PRIMARY KEY,
    name VARCHAR(100),
    email VARCHAR(150)
);

CREATE TABLE Orders (
    order_id INT PRIMARY KEY,
    user_id INT,
    total DECIMAL(10,2),
    FOREIGN KEY (user_id) REFERENCES Users(id)
);

-- Vista para consultar usuarios y sus pedidos
CREATE VIEW UserOrders AS
SELECT u.id, u.name, o.order_id, o.total
FROM Users u
JOIN Orders o ON u.id = o.user_id;

-- Procedimiento almacenado para obtener pedidos de un usuario
DELIMITER //
CREATE PROCEDURE GetUserOrders(IN userId INT)
BEGIN
    SELECT o.order_id, o.total
    FROM Orders o
    WHERE o.user_id = userId;
END //
DELIMITER ;
