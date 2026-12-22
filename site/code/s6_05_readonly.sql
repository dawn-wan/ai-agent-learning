-- 6-5 课：在 PostgreSQL 里为 Agent 创建专用的只读账号。用管理员账号执行一次。
CREATE ROLE agent_reader LOGIN;            -- 密码另外设置，不要写进脚本：\password agent_reader

ALTER ROLE agent_reader SET default_transaction_read_only = on;
ALTER ROLE agent_reader SET statement_timeout = '3s';   -- 单条查询最长 3 秒
ALTER ROLE agent_reader CONNECTION LIMIT 5;             -- 最多 5 个连接，不挤占业务

-- 真正起作用的是授权：上面的设置可以被会话自己改掉，授权不能
GRANT USAGE ON SCHEMA public TO agent_reader;
GRANT SELECT ON products, orders, order_items, refunds TO agent_reader;
GRANT SELECT (id, name, city, is_test, created_at) ON customers TO agent_reader;  -- 没有 phone
