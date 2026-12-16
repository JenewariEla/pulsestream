CREATE TABLE IF NOT EXISTS transactions (
    transaction_id    VARCHAR(36)    NOT NULL,
    batch_id          VARCHAR(40)    NOT NULL,
    customer_id       VARCHAR(20)    NOT NULL,
    transaction_type  ENUM('deposit','transfer','bill_payment','airtime','merchant_payment') NOT NULL,
    amount            DECIMAL(12,2)  NOT NULL,
    currency          CHAR(3)        NOT NULL,
    status            ENUM('completed','pending','failed') NOT NULL,
    channel           VARCHAR(20)    NOT NULL,
    merchant_name     VARCHAR(100)   NULL,
    created_at        DATETIME       NOT NULL,
    loaded_at         TIMESTAMP      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (transaction_id),
    INDEX idx_batch_id (batch_id),
    INDEX idx_created_at (created_at)
) ENGINE=InnoDB;