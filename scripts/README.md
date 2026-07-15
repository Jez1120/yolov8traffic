# 数据库初始化说明

## 文件说明

### init_database.sql
- **用途**: 完整的数据库初始化脚本
- **包含**: 13张表结构 + 初始数据
- **编码**: UTF-8
- **适用于**: 你搭档的电脑上部署

## 使用方法

### 方法1：命令行执行（推荐）

```bash
# Windows (PowerShell)
mysql -u root -p < init_database.sql

# Linux/Mac
mysql -u root -p < init_database.sql
```

### 方法2：MySQL客户端执行

```sql
-- 登录MySQL
mysql -u root -p

-- 执行脚本
source D:\DailyWork\daerxia\SummerExrcise\WisdomTransform\demo\scripts\init_database.sql
```

### 方法3：Python执行（解决编码问题）

```python
import pymysql

# 读取SQL文件
with open('init_database.sql', 'r', encoding='utf-8') as f:
    sql_content = f.read()

# 连接数据库
conn = pymysql.connect(
    host='localhost',
    user='root',
    password='你的密码',
    charset='utf8mb4'
)

cursor = conn.cursor()

# 分割并执行SQL语句
statements = sql_content.split(';')
for stmt in statements:
    stmt = stmt.strip()
    if stmt and not stmt.startswith('--') and not stmt.startswith('SELECT'):
        try:
            cursor.execute(stmt)
        except Exception as e:
            print(f'Error: {e}')

conn.commit()
cursor.close()
conn.close()

print('数据库初始化完成！')
```

## 数据库结构

### 13张表清单

| 序号 | 表名 | 说明 |
|-----|------|------|
| 1 | system_users | 系统用户表 |
| 2 | edge_devices | 边缘设备表 |
| 3 | plate_records | 车牌记录表 |
| 4 | whitelist_vehicles | 白名单车辆表 |
| 5 | congestion_stats | 拥堵统计表 |
| 6 | congestion_stats_hourly | 拥堵统计小时聚合表 |
| 7 | parking_events | 违停事件表 |
| 8 | anomaly_events | 异常事件表 |
| 9 | alerts | 统一告警记录表 |
| 10 | system_monitors | 系统监控日志表 |
| 11 | operation_audits | 操作审计日志表 |
| 12 | system_configs | 系统配置表 |
| 13 | model_versions | 模型版本表 |

## 初始数据

### 默认用户
- 用户名: admin
- 密码: admin123
- 角色: 管理员

### 测试设备
- camera_001: 闸机摄像头
- camera_002: 道路摄像头

### 测试白名单
- 京A12345: 张三
- 京B67890: 李四

### 预置配置
- 违停阈值: 30秒
- 车牌识别置信度阈值: 0.7
- 拥堵网格: 4x4

## 注意事项

1. **执行前确保MySQL已启动**
2. **确保用户有创建数据库权限**
3. **如果数据库已存在，会先删除再创建**
4. **字符集必须是utf8mb4**
5. **如果遇到编码问题，使用Python方法执行**

## 验证方法

```sql
-- 查看数据库
SHOW DATABASES;

-- 使用数据库
USE wisdom_transport;

-- 查看表
SHOW TABLES;

-- 查看表数量
SELECT COUNT(*) FROM information_schema.tables 
WHERE table_schema = 'wisdom_transport';
-- 应该返回 13

-- 查看初始数据
SELECT * FROM system_users;
SELECT * FROM edge_devices;
SELECT * FROM whitelist_vehicles;
SELECT * FROM system_configs;
SELECT * FROM model_versions;
```

## 常见问题

### Q1: 提示"数据库已存在"
A: 脚本会自动删除旧数据库，无需手动处理

### Q2: 字符编码错误
A: 使用Python方法执行，或确保MySQL配置了utf8mb4

### Q3: 权限不足
A: 使用root用户或授予CREATE、DROP权限

### Q4: 表创建失败
A: 检查MySQL版本（需要5.7+），检查存储引擎（需要InnoDB）
