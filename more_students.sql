INSERT INTO students (name, email)
SELECT 'Student ' || g, 'student' || g || '@example.com'
FROM generate_series(4, 20) AS g
ON CONFLICT DO NOTHING;