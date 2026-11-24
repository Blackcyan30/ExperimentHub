-- ExperimentHub | CS 480 | D3
CREATE DATABASE IF NOT EXISTS experimenthub
    CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
USE experimenthub;

CREATE TABLE researcher (
    researcher_id VARCHAR(12) NOT NULL,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(254) NOT NULL,
    affiliation VARCHAR(160) NOT NULL,
    researcher_role VARCHAR(60) NOT NULL,
    PRIMARY KEY (researcher_id),
    UNIQUE (email)
) ENGINE = InnoDB;

CREATE TABLE project (
    project_id VARCHAR(12) NOT NULL,
    title VARCHAR(160) NOT NULL,
    description VARCHAR(500) NOT NULL,
    creation_date DATE NOT NULL,
    status ENUM('active', 'completed', 'archived') NOT NULL,
    lead_researcher_id VARCHAR(12) NOT NULL,
    PRIMARY KEY (project_id),
    FOREIGN KEY (lead_researcher_id)
        REFERENCES researcher (researcher_id) ON DELETE RESTRICT
) ENGINE = InnoDB;

CREATE TABLE model (
    model_id VARCHAR(12) NOT NULL,
    name VARCHAR(120) NOT NULL,
    architecture VARCHAR(80) NOT NULL,
    framework VARCHAR(80) NOT NULL,
    creator_id VARCHAR(12) NOT NULL,
    description VARCHAR(500) NOT NULL,
    storage_uri VARCHAR(500) NOT NULL,
    PRIMARY KEY (model_id),
    FOREIGN KEY (creator_id)
        REFERENCES researcher (researcher_id) ON DELETE RESTRICT
) ENGINE = InnoDB;

CREATE TABLE model_version (
    model_version_id VARCHAR(12) NOT NULL,
    model_id VARCHAR(12) NOT NULL,
    version_number INT UNSIGNED NOT NULL,
    previous_version_id VARCHAR(12),
    PRIMARY KEY (model_version_id),
    UNIQUE (model_id, version_number),
    FOREIGN KEY (model_id)
        REFERENCES model (model_id) ON DELETE RESTRICT,
    FOREIGN KEY (previous_version_id)
        REFERENCES model_version (model_version_id) ON DELETE RESTRICT,
    CHECK (version_number > 0)
) ENGINE = InnoDB;

CREATE TABLE dataset (
    dataset_id VARCHAR(12) NOT NULL,
    name VARCHAR(120) NOT NULL,
    version_number INT UNSIGNED NOT NULL,
    description VARCHAR(500) NOT NULL,
    source VARCHAR(160) NOT NULL,
    size_bytes BIGINT UNSIGNED NOT NULL,
    storage_uri VARCHAR(500) NOT NULL,
    preprocessing_details VARCHAR(500) NOT NULL,
    PRIMARY KEY (dataset_id),
    UNIQUE (name, version_number),
    CHECK (version_number > 0)
) ENGINE = InnoDB;

CREATE TABLE configuration (
    configuration_id VARCHAR(12) NOT NULL,
    learning_rate DECIMAL(14,10) NOT NULL,
    batch_size INT UNSIGNED NOT NULL,
    optimizer VARCHAR(60) NOT NULL,
    weight_decay DECIMAL(14,10) NOT NULL,
    training_epochs INT UNSIGNED NOT NULL,
    PRIMARY KEY (configuration_id),
    CHECK (learning_rate > 0 AND batch_size > 0),
    CHECK (weight_decay >= 0 AND training_epochs > 0)
) ENGINE = InnoDB;

CREATE TABLE experiment (
    experiment_id VARCHAR(12) NOT NULL,
    name VARCHAR(160) NOT NULL,
    project_id VARCHAR(12) NOT NULL,
    researcher_id VARCHAR(12) NOT NULL,
    model_version_id VARCHAR(12) NOT NULL,
    dataset_id VARCHAR(12) NOT NULL,
    configuration_id VARCHAR(12) NOT NULL,
    start_time DATETIME,
    end_time DATETIME,
    random_seed BIGINT UNSIGNED NOT NULL,
    status ENUM('pending', 'running', 'completed', 'failed') NOT NULL,
    gpu_type VARCHAR(100),
    gpu_count SMALLINT UNSIGNED NOT NULL,
    code_commit CHAR(40) NOT NULL,
    token_usage BIGINT UNSIGNED,
    computational_cost DECIMAL(12,4),
    PRIMARY KEY (experiment_id),
    FOREIGN KEY (project_id)
        REFERENCES project (project_id) ON DELETE RESTRICT,
    FOREIGN KEY (researcher_id)
        REFERENCES researcher (researcher_id) ON DELETE RESTRICT,
    FOREIGN KEY (model_version_id)
        REFERENCES model_version (model_version_id) ON DELETE RESTRICT,
    FOREIGN KEY (dataset_id)
        REFERENCES dataset (dataset_id) ON DELETE RESTRICT,
    FOREIGN KEY (configuration_id)
        REFERENCES configuration (configuration_id) ON DELETE RESTRICT,
    CHECK (end_time IS NULL OR (start_time IS NOT NULL AND end_time >= start_time)),
    CHECK (
        (status = 'pending' AND start_time IS NULL AND end_time IS NULL)
        OR (status = 'running' AND start_time IS NOT NULL AND end_time IS NULL)
        OR (status = 'completed' AND start_time IS NOT NULL AND end_time IS NOT NULL)
        OR (status = 'failed' AND
            ((start_time IS NULL AND end_time IS NULL) OR
             (start_time IS NOT NULL AND end_time IS NOT NULL)))
    ),
    CHECK (gpu_count = 0 OR gpu_type IS NOT NULL),
    CHECK (computational_cost >= 0)
) ENGINE = InnoDB;

CREATE TABLE evaluation_result (
    result_id VARCHAR(12) NOT NULL,
    experiment_id VARCHAR(12) NOT NULL,
    metric_name VARCHAR(80) NOT NULL,
    numeric_value DECIMAL(20,8) NOT NULL,
    PRIMARY KEY (result_id),
    UNIQUE (experiment_id, metric_name),
    FOREIGN KEY (experiment_id)
        REFERENCES experiment (experiment_id) ON DELETE CASCADE
) ENGINE = InnoDB;

CREATE TABLE researcher_interest (
    researcher_id VARCHAR(12) NOT NULL,
    interest VARCHAR(120) NOT NULL,
    PRIMARY KEY (researcher_id, interest),
    FOREIGN KEY (researcher_id)
        REFERENCES researcher (researcher_id) ON DELETE CASCADE
) ENGINE = InnoDB;

CREATE TABLE project_membership (
    researcher_id VARCHAR(12) NOT NULL,
    project_id VARCHAR(12) NOT NULL,
    join_date DATE NOT NULL,
    project_role VARCHAR(60) NOT NULL,
    PRIMARY KEY (researcher_id, project_id),
    FOREIGN KEY (researcher_id)
        REFERENCES researcher (researcher_id) ON DELETE CASCADE,
    FOREIGN KEY (project_id)
        REFERENCES project (project_id) ON DELETE CASCADE
) ENGINE = InnoDB;
