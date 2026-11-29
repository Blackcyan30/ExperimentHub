-- ExperimentHub | Reset database to original D3 state
DROP DATABASE IF EXISTS experimenthub;

SOURCE schema.sql;
SOURCE data.sql;

-- ExperimentHub | 12 Queries
USE experimenthub;

-- 1. Retrieve experiment details along with the responsible researcher,
--    associated project, and dataset used.
-- D1: R16, R17, R19. Requirement: 3+ table JOIN.
SELECT
    e.experiment_id,
    e.name AS experiment_name,
    e.status,
    e.start_time,
    e.end_time,
    e.computational_cost,
    r.full_name AS researcher_name,
    p.title AS project_title,
    d.name AS dataset_name
FROM experiment e
JOIN researcher r ON e.researcher_id = r.researcher_id
JOIN project p ON e.project_id = p.project_id
JOIN dataset d ON e.dataset_id = d.dataset_id
ORDER BY e.experiment_id;

-- 2. List researchers participating in each project and their project roles.
-- D1: R13, R15. Requirement: 3+ table JOIN.
SELECT
    p.title,
    r.full_name,
    pm.project_role,
    pm.join_date
FROM project p
JOIN project_membership pm ON p.project_id = pm.project_id
JOIN researcher r ON pm.researcher_id = r.researcher_id
ORDER BY p.title, r.full_name;

-- 3. Find projects with at least three experiments.
-- D1: R16. Requirement: GROUP BY + HAVING.
SELECT
    project_id,
    COUNT(*) AS experiment_count
FROM experiment
GROUP BY project_id
HAVING COUNT(*) >= 3;

-- 4. Find researchers who have participated in more than one project.
-- D1: R13. Requirement: GROUP BY + HAVING.
SELECT
    researcher_id,
    COUNT(*) AS project_count
FROM project_membership
GROUP BY researcher_id
HAVING COUNT(*) > 1;

-- 5. Find the configuration with the lowest validation loss.
-- D1: R26. Requirement: Subquery.
SELECT e.configuration_id, r.numeric_value AS validation_loss
FROM experiment e
JOIN evaluation_result r ON e.experiment_id = r.experiment_id
WHERE e.model_version_id = 'V3'
AND r.metric_name = 'Validation Loss'
AND r.numeric_value = (
    SELECT MIN(r.numeric_value)
    FROM experiment e
    JOIN evaluation_result r ON e.experiment_id = r.experiment_id
    WHERE e.model_version_id = 'V3'
    AND r.metric_name = 'Validation Loss'
);

-- 6. Find the best-performing model version on dataset D1.
-- D1: R22. Requirement: Subquery.
SELECT DISTINCT e.model_version_id, r.numeric_value AS f1_score
FROM experiment e
JOIN evaluation_result r ON e.experiment_id = r.experiment_id
WHERE e.dataset_id = 'D1'
AND r.metric_name = 'F1'
AND r.numeric_value = (
    SELECT MAX(r.numeric_value)
    FROM experiment e
    JOIN evaluation_result r ON e.experiment_id = r.experiment_id
    WHERE e.dataset_id = 'D1'
    AND r.metric_name = 'F1'
);

-- 7. Rank model version runs by F1 score within each dataset.
-- D1: R22. Requirement: Window function with PARTITION BY.
SELECT
    e.dataset_id,
    e.model_version_id,
    e.experiment_id,
    r.numeric_value AS f1_score,
    RANK() OVER (
        PARTITION BY e.dataset_id
        ORDER BY r.numeric_value DESC
    ) AS performance_rank
FROM experiment e
JOIN evaluation_result r ON e.experiment_id = r.experiment_id
WHERE r.metric_name = 'F1';

-- 8. Compare performance across repeated experimental runs.
-- D1: R23. Requirement: Window function with PARTITION BY.
SELECT
    e.experiment_id,
    e.model_version_id,
    e.dataset_id,
    e.configuration_id,
    e.random_seed,
    r.numeric_value AS f1_score,
    AVG(r.numeric_value) OVER (
        PARTITION BY e.model_version_id,
                     e.dataset_id,
                     e.configuration_id
    ) AS average_f1,
    STDDEV_SAMP(r.numeric_value) OVER (
        PARTITION BY e.model_version_id,
                     e.dataset_id,
                     e.configuration_id
    ) AS stddev_f1
FROM experiment e
JOIN evaluation_result r ON e.experiment_id = r.experiment_id
WHERE r.metric_name = 'F1'
AND e.status = 'completed';

-- 9. List all datasets and their associated experiments.
-- D1: R19. Requirement: Outer JOIN.
SELECT
    d.dataset_id,
    d.name,
    e.experiment_id
FROM dataset d
LEFT JOIN experiment e ON d.dataset_id = e.dataset_id;

-- 10. Add a researcher to an existing project.
-- D1: R13, R15. Requirement: DML involving a foreign key.
INSERT INTO project_membership VALUES ('R2', 'P2', '2026-11-28', 'Contributor');

-- 11. Create and retrieve a view of active experiments.
-- D1: R24. Requirement: CREATE VIEW and subsequent usage.
CREATE VIEW active_experiments AS
SELECT
    e.experiment_id,
    e.name AS experiment_name,
    e.status,
    p.title AS project_title,
    r.full_name AS researcher_name,
    m.name AS model_name
FROM experiment e
JOIN project p ON e.project_id = p.project_id
JOIN researcher r ON e.researcher_id = r.researcher_id
JOIN model_version mv ON e.model_version_id = mv.model_version_id
JOIN model m ON mv.model_id = m.model_id
WHERE e.status IN ('running', 'pending');

SELECT * FROM active_experiments;

-- 12. Update the computational costs of two experiments atomically.
-- D1: R11. Requirement: Transaction.
START TRANSACTION; 
UPDATE experiment
SET computational_cost = 1.50
WHERE experiment_id = 'E1';

UPDATE experiment
SET computational_cost = 1.60
WHERE experiment_id = 'E2';

COMMIT;