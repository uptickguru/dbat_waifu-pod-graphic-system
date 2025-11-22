-- Waifu Content Management System Database Schema

-- Channels table for managing different content channels
CREATE TABLE channels (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(100) NOT NULL UNIQUE,
    description TEXT,
    content_theme VARCHAR(50) NOT NULL, -- 'cute', 'sexy', 'fantasy', 'anime', 'mature'
    allows_adult_content BOOLEAN DEFAULT FALSE,
    is_active BOOLEAN DEFAULT TRUE,
    batch_size_min INTEGER DEFAULT 12,
    batch_size_max INTEGER DEFAULT 30,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Image batches for tracking generation jobs
CREATE TABLE image_batches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    channel_id INTEGER NOT NULL,
    batch_name VARCHAR(200) NOT NULL,
    status VARCHAR(20) DEFAULT 'pending', -- 'pending', 'generating', 'grading', 'completed', 'failed'
    total_images INTEGER DEFAULT 0,
    processed_images INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP,
    FOREIGN KEY (channel_id) REFERENCES channels(id)
);

-- Individual images with grading metadata
CREATE TABLE images (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    batch_id INTEGER NOT NULL,
    channel_id INTEGER NOT NULL,
    file_path VARCHAR(500) NOT NULL,
    file_name VARCHAR(255) NOT NULL,
    original_file_name VARCHAR(255),
    width INTEGER DEFAULT 1024,
    height INTEGER DEFAULT 1024,
    file_size_bytes INTEGER,
    format VARCHAR(10) DEFAULT 'png',
    
    -- Grading scores (0-100)
    quality_score DECIMAL(5,2),
    adult_content_score DECIMAL(5,2),
    distortion_score DECIMAL(5,2), -- Lower is better (less distortion)
    attraction_score DECIMAL(5,2),
    overall_score DECIMAL(5,2),
    
    -- Content classification
    content_rating VARCHAR(20) DEFAULT 'safe', -- 'safe', 'suggestive', 'adult'
    has_distortion BOOLEAN DEFAULT FALSE,
    is_nft_quality BOOLEAN DEFAULT FALSE,
    is_stock_quality BOOLEAN DEFAULT FALSE,
    
    -- Metadata
    generation_prompt TEXT,
    generation_seed INTEGER,
    generation_params JSON,
    grading_metadata JSON,
    
    -- Status and distribution
    status VARCHAR(20) DEFAULT 'pending', -- 'pending', 'graded', 'approved', 'rejected', 'published'
    distribution_status VARCHAR(20) DEFAULT 'pending', -- 'pending', 'queued', 'published', 'failed'
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    graded_at TIMESTAMP,
    published_at TIMESTAMP,
    
    FOREIGN KEY (batch_id) REFERENCES image_batches(id),
    FOREIGN KEY (channel_id) REFERENCES channels(id)
);

-- Platform configurations
CREATE TABLE platforms (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(100) NOT NULL UNIQUE,
    platform_type VARCHAR(50) NOT NULL, -- 'onlyfans', 'patreon', 'fanhouse', etc.
    api_endpoint VARCHAR(500),
    api_key_encrypted TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    supports_adult_content BOOLEAN DEFAULT FALSE,
    max_daily_posts INTEGER DEFAULT 10,
    config_json JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_sync_at TIMESTAMP
);

-- Published content tracking
CREATE TABLE published_content (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    image_id INTEGER NOT NULL,
    platform_id INTEGER NOT NULL,
    platform_post_id VARCHAR(100),
    platform_url VARCHAR(500),
    caption TEXT,
    hashtags TEXT,
    
    -- Publishing metadata
    scheduled_at TIMESTAMP,
    published_at TIMESTAMP,
    status VARCHAR(20) DEFAULT 'pending', -- 'pending', 'published', 'failed', 'removed'
    
    -- Performance metrics
    views INTEGER DEFAULT 0,
    likes INTEGER DEFAULT 0,
    comments INTEGER DEFAULT 0,
    revenue_generated DECIMAL(10,2) DEFAULT 0.00,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (image_id) REFERENCES images(id),
    FOREIGN KEY (platform_id) REFERENCES platforms(id)
);

-- NFT candidates tracking
CREATE TABLE nft_candidates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    image_id INTEGER NOT NULL,
    estimated_value DECIMAL(10,2),
    rarity_score DECIMAL(5,2),
    market_trends JSON,
    minting_status VARCHAR(20) DEFAULT 'candidate', -- 'candidate', 'minting', 'minted', 'sold'
    blockchain VARCHAR(50),
    token_id VARCHAR(100),
    minted_at TIMESTAMP,
    sold_at TIMESTAMP,
    sale_price DECIMAL(10,2),
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (image_id) REFERENCES images(id)
);

-- System configuration and settings
CREATE TABLE system_config (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    config_key VARCHAR(100) NOT NULL UNIQUE,
    config_value TEXT,
    config_type VARCHAR(20) DEFAULT 'string', -- 'string', 'number', 'boolean', 'json'
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Job queue for batch processing
CREATE TABLE processing_jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_type VARCHAR(50) NOT NULL, -- 'generate', 'grade', 'publish', 'nft_analysis'
    batch_id INTEGER,
    channel_id INTEGER,
    platform_id INTEGER,
    
    status VARCHAR(20) DEFAULT 'pending', -- 'pending', 'running', 'completed', 'failed', 'cancelled'
    priority INTEGER DEFAULT 5, -- 1-10, higher is more important
    
    -- Job parameters
    job_params JSON,
    
    -- Progress tracking
    progress_percent DECIMAL(5,2) DEFAULT 0.00,
    current_step VARCHAR(100),
    total_steps INTEGER DEFAULT 1,
    completed_steps INTEGER DEFAULT 0,
    
    -- Results
    result_data JSON,
    error_message TEXT,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    
    FOREIGN KEY (batch_id) REFERENCES image_batches(id),
    FOREIGN KEY (channel_id) REFERENCES channels(id),
    FOREIGN KEY (platform_id) REFERENCES platforms(id)
);

-- Insert default channels
INSERT INTO channels (name, description, content_theme, allows_adult_content, batch_size_min, batch_size_max) VALUES
('Kawaii Corner', 'Cute and wholesome anime-style characters', 'cute', FALSE, 12, 25),
('Fantasy Realm', 'Magical and fantasy-themed characters', 'fantasy', FALSE, 15, 30),
('Anime Style', 'Classic anime aesthetic characters', 'anime', FALSE, 12, 28),
('Sultry Vibes', 'Slightly suggestive but tasteful content', 'suggestive', TRUE, 12, 20),
('Mature Content', 'Adult-oriented but non-pornographic content', 'mature', TRUE, 10, 18);

-- Insert default system configuration
INSERT INTO system_config (config_key, config_value, config_type, description) VALUES
('sd_model_path', '/models/sd1.5', 'string', 'Path to Stable Diffusion 1.5 model'),
('default_image_size', '1024', 'number', 'Default image generation size'),
('quality_threshold', '70', 'number', 'Minimum quality score for approval'),
('adult_content_threshold', '30', 'number', 'Maximum adult content score for safe channels'),
('distortion_threshold', '25', 'number', 'Maximum distortion score (lower is better)'),
('nft_quality_threshold', '85', 'number', 'Minimum score for NFT consideration'),
('stock_quality_threshold', '80', 'number', 'Minimum score for stock image consideration'),
('max_concurrent_jobs', '3', 'number', 'Maximum concurrent processing jobs'),
('idle_generation_enabled', 'true', 'boolean', 'Enable stock image generation during idle time');