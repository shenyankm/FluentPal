SELECT 'CREATE DATABASE fluentpal_test OWNER fluentpal'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'fluentpal_test')\gexec
