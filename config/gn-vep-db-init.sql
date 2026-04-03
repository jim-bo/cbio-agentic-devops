-- Create VEP user with mysql_native_password auth for compatibility with
-- Ensembl VEP's Perl DBI client, which doesn't support caching_sha2_password.
-- The genomenexus/homo-sapiens-core image uses MySQL 8.0 which defaults to
-- caching_sha2_password, causing "Authentication requires secure connection" errors.
CREATE USER IF NOT EXISTS 'vep_user'@'%' IDENTIFIED WITH mysql_native_password BY 'vep_password';
GRANT ALL PRIVILEGES ON *.* TO 'vep_user'@'%';
FLUSH PRIVILEGES;
