-- Database used by the backend test suite (see backend/tests/conftest.py).
CREATE DATABASE IF NOT EXISTS manage2_test CHARACTER SET utf8mb4;
GRANT ALL PRIVILEGES ON manage2_test.* TO 'manage2'@'%';
