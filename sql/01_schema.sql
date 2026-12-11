-- =====================================================================
-- E-Commerce Customer & Sales Analytics  |  MySQL 8.0
-- 01_schema.sql : database and tables (star schema)
-- Run automatically by:  python -m src.load_mysql
-- =====================================================================
DROP DATABASE IF EXISTS ecommerce_analytics;
CREATE DATABASE ecommerce_analytics;
USE ecommerce_analytics;

CREATE TABLE customers (
    customer_id    VARCHAR(10)  PRIMARY KEY,
    customer_name  VARCHAR(60)  NOT NULL,
    segment        VARCHAR(20)  NOT NULL
);

CREATE TABLE products (
    product_id     VARCHAR(20)  PRIMARY KEY,
    product_name   VARCHAR(200) NOT NULL,
    category       VARCHAR(30)  NOT NULL,
    sub_category   VARCHAR(30)  NOT NULL
);

CREATE TABLE regional_managers (
    region            VARCHAR(10) PRIMARY KEY,
    regional_manager  VARCHAR(60) NOT NULL
);

CREATE TABLE orders (
    order_id       VARCHAR(20)  PRIMARY KEY,
    order_date     DATE         NOT NULL,
    ship_date      DATE         NOT NULL,
    ship_mode      VARCHAR(20)  NOT NULL,
    customer_id    VARCHAR(10)  NOT NULL,
    country        VARCHAR(30)  NOT NULL,
    city           VARCHAR(40)  NOT NULL,
    state          VARCHAR(30)  NOT NULL,
    postal_code    CHAR(5)      NOT NULL,
    region         VARCHAR(10)  NOT NULL,
    city_state     VARCHAR(80)  NOT NULL,
    days_to_ship   INT          NOT NULL,
    is_returned    TINYINT      NOT NULL DEFAULT 0,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
    FOREIGN KEY (region)      REFERENCES regional_managers(region)
);

CREATE TABLE order_items (
    row_id         INT          PRIMARY KEY,
    order_id       VARCHAR(20)  NOT NULL,
    product_id     VARCHAR(20)  NOT NULL,
    quantity       INT          NOT NULL,
    sales          DECIMAL(12,4) NOT NULL,   -- revenue after discount
    discount       DECIMAL(4,2)  NOT NULL,
    profit         DECIMAL(12,4) NOT NULL,
    cost           DECIMAL(12,4) NOT NULL,   -- sales - profit
    FOREIGN KEY (order_id)   REFERENCES orders(order_id),
    FOREIGN KEY (product_id) REFERENCES products(product_id)
);

CREATE TABLE returns (
    order_id       VARCHAR(20)  PRIMARY KEY,
    FOREIGN KEY (order_id) REFERENCES orders(order_id)
);

CREATE INDEX idx_orders_date     ON orders(order_date);
CREATE INDEX idx_orders_customer ON orders(customer_id);
CREATE INDEX idx_items_order     ON order_items(order_id);
CREATE INDEX idx_items_product   ON order_items(product_id);

-- One row per order line with everything needed for analysis
CREATE OR REPLACE VIEW vw_sales AS
SELECT  oi.row_id, o.order_id, o.order_date, o.ship_mode, o.days_to_ship,
        o.customer_id, c.customer_name, c.segment,
        o.city, o.state, o.city_state, o.region,
        p.product_id, p.product_name, p.category, p.sub_category,
        oi.quantity, oi.sales, oi.discount, oi.profit, oi.cost,
        o.is_returned
FROM order_items oi
JOIN orders    o ON o.order_id    = oi.order_id
JOIN customers c ON c.customer_id = o.customer_id
JOIN products  p ON p.product_id  = oi.product_id;
