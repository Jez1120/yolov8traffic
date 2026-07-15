"""
详细检查路由匹配
"""
import sys
sys.path.insert(0, 'backend')

from fastapi import FastAPI
from app.api.auth import router as auth_router
from app.core.config import settings

app = FastAPI()
app.include_router(auth_router, prefix=f"{settings.API_PREFIX}/auth", tags=["认证"])

print("检查路由匹配:")
print("-" * 60)

# 检查app.router的结构
print(f"app.router类型: {type(app.router)}")
print(f"app.router.routes数量: {len(app.router.routes)}")

for i, route in enumerate(app.router.routes):
    print(f"\n路由 {i+1}:")
    print(f"  类型: {type(route).__name__}")
    if hasattr(route, 'path'):
        print(f"  路径: {route.path}")
    if hasattr(route, 'routes'):
        print(f"  子路由数: {len(route.routes)}")
        for j, sub_route in enumerate(route.routes):
            print(f"    子路由 {j+1}: {sub_route.path} {sub_route.methods if hasattr(sub_route, 'methods') else ''}")

print("\n" + "=" * 60)
print("测试实际请求:")
print("=" * 60)

# 模拟请求
from starlette.routing import Match

test_cases = [
    ("POST", "/api/auth/login"),
    ("GET", "/api/auth/info"),
]

for method, path in test_cases:
    print(f"\n测试: {method} {path}")
    scope = {"type": "http", "method": method, "path": path}

    # 遍历所有路由尝试匹配
    for route in app.router.routes:
        if hasattr(route, 'matches'):
            match, child_scope = route.matches(scope)
            print(f"  路由 {type(route).__name__}: match={match}")
            if match != Match.NONE:
                print(f"    -> 匹配成功!")
                break
