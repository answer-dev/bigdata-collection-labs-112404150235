-- 运行 init_database.py 创建数据库后，在该库中执行以下建表语句。
CREATE TABLE IF NOT EXISTS info (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    description TEXT NOT NULL,
    UNIQUE KEY uq_info_name (name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS douban_books (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    category VARCHAR(50) NOT NULL,
    rating DECIMAL(3,1) NULL,
    rating_text VARCHAR(100) NOT NULL,
    publication_info TEXT NOT NULL,
    summary TEXT NOT NULL,
    detail_url TEXT NOT NULL,
    url_hash CHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    UNIQUE KEY uq_books_url (url_hash)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS anjuke_houses (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    details_text TEXT NOT NULL,
    total_price_text VARCHAR(100) NOT NULL,
    unit_price_text VARCHAR(100) NOT NULL,
    detail_url TEXT NOT NULL,
    url_hash CHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    UNIQUE KEY uq_houses_url (url_hash)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
