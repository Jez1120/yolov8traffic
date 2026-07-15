import pymysql
import re

conn = pymysql.connect(
    host='localhost',
    port=3306,
    user='root',
    password='Jez1',
    charset='utf8mb4'
)
cursor = conn.cursor()

with open(r'C:\Users\60509\Desktop\SummerExereciseII\wisdom-transform-master\scripts\init_database.sql', 'r', encoding='utf-8') as f:
    sql_content = f.read()

lines = sql_content.split('\n')
clean_lines = []
for line in lines:
    stripped = line.strip()
    if stripped.startswith('--') or stripped == '':
        continue
    if stripped.startswith('--'):
        continue
    clean_lines.append(line)

clean_sql = '\n'.join(clean_lines)

statements = re.split(r';\s*\n', clean_sql)

success = 0
errors = 0
for stmt in statements:
    stmt = stmt.strip()
    if not stmt:
        continue
    try:
        cursor.execute(stmt)
        success += 1
    except Exception as e:
        errors += 1
        print(f'Error: {e}')
        print(f'SQL: {stmt[:100]}...')
        print()

conn.commit()
cursor.close()
conn.close()
print(f'Database initialization complete! Success: {success}, Errors: {errors}')
