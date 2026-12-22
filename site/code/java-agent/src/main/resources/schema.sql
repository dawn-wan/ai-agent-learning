-- 9-5 课：费用报销单。数据是虚构的
CREATE TABLE expense (id INT PRIMARY KEY, applicant VARCHAR(20), type VARCHAR(20), amount DECIMAL(10,2), days INT, note VARCHAR(200),
                      status VARCHAR(20) DEFAULT 'PENDING', version INT DEFAULT 0);
CREATE TABLE suggestion (id IDENTITY PRIMARY KEY, expense_id INT, expense_version INT, decision VARCHAR(20), reasons VARCHAR(2000), created_at TIMESTAMP DEFAULT now());
CREATE TABLE audit (id IDENTITY PRIMARY KEY, expense_id INT, who VARCHAR(20), action VARCHAR(40), detail VARCHAR(2000), created_at TIMESTAMP DEFAULT now());
