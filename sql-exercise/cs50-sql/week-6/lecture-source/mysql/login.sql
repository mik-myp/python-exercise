-- 演示如何操作 MySQL 数据库

-- 通过 Docker 启动 MySQL 服务；这是 shell 命令
docker container run --name mysql -p 3306:3306 -v /workspaces/$RepositoryName:/mnt -e MYSQL_ROOT_PASSWORD=crimson -d mysql

-- 登录；课堂示例密码为 crimson，须使用自己环境的凭据
mysql -h 127.0.0.1 -P 3306 -u root -p

-- 列出服务器上当前账户可见的数据库
SHOW DATABASES;
