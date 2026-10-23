-- 演示如何操作 MySQL 数据库

-- 启动已有 Docker 容器；这是 shell 命令
docker start mysql

-- 登录；这是 shell 命令
mysql -u root -h 127.0.0.1 -P 3306 -p

-- 列出服务器上当前账户可见的数据库
SHOW DATABASES;
