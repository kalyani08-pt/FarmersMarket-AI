
-- ==========================================
-- FARMER'S MARKET V2
-- PostgreSQL Database Schema
-- ==========================================


-- 1. USERS

CREATE TABLE IF NOT EXISTS users (

    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    clerk_id VARCHAR(255) NOT NULL UNIQUE,

    full_name VARCHAR(150) NOT NULL,

    email VARCHAR(255) NOT NULL UNIQUE,

    role VARCHAR(20) NOT NULL
        CHECK (role IN ('farmer', 'consumer')),

    profile_image_url TEXT,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()

);


-- 2. FARMER PROFILES

CREATE TABLE IF NOT EXISTS farmer_profiles (

    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    user_id BIGINT NOT NULL UNIQUE
        REFERENCES users(id),

    farm_name VARCHAR(150) NOT NULL,

    location VARCHAR(200) NOT NULL,

    description TEXT,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()

);


-- 3. CUSTOMER PROFILES

CREATE TABLE IF NOT EXISTS customer_profiles (

    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    user_id BIGINT NOT NULL UNIQUE
        REFERENCES users(id),

    delivery_address TEXT,

    city VARCHAR(100),

    postal_code VARCHAR(15),

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()

);


-- 4. PRODUCT CATEGORIES

CREATE TABLE IF NOT EXISTS categories (

    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    name VARCHAR(100) NOT NULL UNIQUE,

    description TEXT

);


-- 5. PRODUCTS

CREATE TABLE IF NOT EXISTS products (

    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    farmer_id BIGINT NOT NULL
        REFERENCES farmer_profiles(id),

    category_id BIGINT NOT NULL
        REFERENCES categories(id),

    name VARCHAR(150) NOT NULL,

    description TEXT,

    unit_price NUMERIC(12, 2) NOT NULL
        CHECK (unit_price > 0),

    stock_quantity INTEGER NOT NULL DEFAULT 0
        CHECK (stock_quantity >= 0),

    unit VARCHAR(20) NOT NULL DEFAULT 'kg'
        CHECK (
            unit IN ('kg', 'gram', 'litre', 'piece', 'dozen', 'bunch')
        ),

    image_url TEXT,

    is_active BOOLEAN NOT NULL DEFAULT TRUE,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()

);


-- 6. SHOPPING CART

CREATE TABLE IF NOT EXISTS cart_items (

    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    customer_id BIGINT NOT NULL
        REFERENCES customer_profiles(id)
        ON DELETE CASCADE,

    product_id BIGINT NOT NULL
        REFERENCES products(id),

    quantity INTEGER NOT NULL
        CHECK (quantity > 0),

    added_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    UNIQUE (customer_id, product_id)

);


-- 7. ORDERS

CREATE TABLE IF NOT EXISTS orders (

    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    customer_id BIGINT NOT NULL
        REFERENCES customer_profiles(id),

    farmer_id BIGINT NOT NULL
        REFERENCES farmer_profiles(id),

    total_amount NUMERIC(14, 2) NOT NULL
        CHECK (total_amount >= 0),

    delivery_address TEXT NOT NULL,

    status VARCHAR(20) NOT NULL DEFAULT 'pending'
        CHECK (
            status IN (
                'pending',
                'confirmed',
                'completed',
                'cancelled'
            )
        ),

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()

);


-- 8. ORDER ITEMS

CREATE TABLE IF NOT EXISTS order_items (

    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    order_id BIGINT NOT NULL
        REFERENCES orders(id),

    product_id BIGINT NOT NULL
        REFERENCES products(id),

    product_name VARCHAR(150) NOT NULL,

    quantity INTEGER NOT NULL
        CHECK (quantity > 0),

    unit VARCHAR(20) NOT NULL,

    price_at_purchase NUMERIC(12, 2) NOT NULL
        CHECK (price_at_purchase > 0),

    subtotal NUMERIC(14, 2)
        GENERATED ALWAYS AS (
            quantity * price_at_purchase
        ) STORED,

    UNIQUE (order_id, product_id)

);


-- ==========================================
-- DATABASE INDEXES
-- ==========================================

CREATE INDEX IF NOT EXISTS idx_products_farmer
    ON products(farmer_id);

CREATE INDEX IF NOT EXISTS idx_products_category
    ON products(category_id);

CREATE INDEX IF NOT EXISTS idx_products_active
    ON products(is_active);

CREATE INDEX IF NOT EXISTS idx_products_name
    ON products(LOWER(name));

CREATE INDEX IF NOT EXISTS idx_cart_product
    ON cart_items(product_id);

CREATE INDEX IF NOT EXISTS idx_orders_customer
    ON orders(customer_id);

CREATE INDEX IF NOT EXISTS idx_orders_farmer
    ON orders(farmer_id);

CREATE INDEX IF NOT EXISTS idx_orders_status
    ON orders(status);

CREATE INDEX IF NOT EXISTS idx_orders_created
    ON orders(created_at);

CREATE INDEX IF NOT EXISTS idx_order_items_product
    ON order_items(product_id);


-- ==========================================
-- DEFAULT PRODUCT CATEGORIES
-- ==========================================

INSERT INTO categories (name, description)

VALUES

    ('Vegetables', 'Fresh seasonal vegetables'),

    ('Fruits', 'Fresh farm-grown fruits'),

    ('Grains', 'Rice, wheat and other grains'),

    ('Pulses', 'Lentils, beans and legumes'),

    ('Dairy', 'Milk and dairy products'),

    ('Spices', 'Farm-grown herbs and spices'),

    ('Organic Produce', 'Organic agricultural produce'),

    ('Other', 'Other agricultural products')

ON CONFLICT (name) DO NOTHING;
