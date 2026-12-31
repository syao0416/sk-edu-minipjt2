-- DB 볼륨이 비어 있는 첫 실행 때만 동작한다
\set ON_ERROR_STOP on
\getenv target_password TARGET_DB_PASSWORD
\getenv security_password SECURITY_DB_PASSWORD

CREATE ROLE target_user LOGIN PASSWORD :'target_password';
CREATE ROLE security_user LOGIN PASSWORD :'security_password';

CREATE DATABASE target_db OWNER target_user;
CREATE DATABASE security_db OWNER security_user;

-- 기본값은 모든 계정이 모든 DB에 접속할 수 있으므로 막는다 (Owner와 관리자는 계속 접속 가능)
REVOKE CONNECT, TEMPORARY ON DATABASE target_db, security_db, postgres, template1 FROM PUBLIC;
