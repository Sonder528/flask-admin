"""
测试脚本：使用 Flask 测试客户端验证四条链路

运行方式：
    python test_four_links.py
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from flask import Flask
from flask_admin import Admin, expose
from flask_admin.contrib.sqla import ModelView
from flask_sqlalchemy import SQLAlchemy
from urllib.parse import urlparse, parse_qs
import json


def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = "123456790"
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["WTF_CSRF_ENABLED"] = False
    app.config["TESTING"] = True

    db = SQLAlchemy(app)

    class User(db.Model):
        id = db.Column(db.Integer, primary_key=True)
        name = db.Column(db.String(100))
        email = db.Column(db.String(100))
        status = db.Column(db.String(20))
        age = db.Column(db.Integer)

    class UserView(ModelView):
        column_list = ["id", "name", "email", "status", "age"]
        column_searchable_list = ["name", "email"]
        column_filters = ["name", "status", "age"]
        can_view_details = True
        can_delete = True
        can_edit = True
        page_size = 5

        @expose("/test-preserved-url/")
        def test_preserved_url(self):
            from flask import jsonify
            preserved_url = self.get_preserved_list_url()
            view_args = self._get_list_extra_args()
            return jsonify({
                "preserved_url": preserved_url,
                "page": view_args.page,
                "sort": view_args.sort,
                "sort_desc": view_args.sort_desc,
                "search": view_args.search,
                "filters": view_args.filters,
                "extra_args": view_args.extra_args,
            })

        @expose("/test-generate-url/")
        def test_generate_url(self):
            from flask import jsonify, request
            filters_param = request.args.getlist("filters")
            search = request.args.get("search")
            page = request.args.get("page", type=int)
            sort = request.args.get("sort", type=int)
            sort_desc = request.args.get("desc", type=int) == 1
            
            filters = []
            for fp in filters_param:
                if ":" in fp:
                    col, val = fp.split(":", 1)
                    filters.append((col, val))
            
            url = self.get_list_url_for_filters(
                filters=filters if filters else None,
                search=search,
                page=page,
                sort=sort,
                sort_desc=sort_desc,
            )
            return jsonify({"generated_url": url})

    admin = Admin(app, name="Test")
    admin.add_view(UserView(User, db.session, name="User"))

    with app.app_context():
        db.create_all()
        users = [
            User(id=1, name="John Doe", email="john@example.com", status="active", age=30),
            User(id=2, name="Jane Smith", email="jane@example.com", status="active", age=25),
            User(id=3, name="Bob Wilson", email="bob@example.com", status="inactive", age=35),
            User(id=4, name="Alice Brown", email="alice@example.com", status="active", age=28),
            User(id=5, name="Charlie Davis", email="charlie@example.com", status="active", age=32),
            User(id=6, name="Diana Evans", email="diana@example.com", status="inactive", age=40),
            User(id=7, name="Edward Fox", email="edward@example.com", status="active", age=22),
            User(id=8, name="Fiona Grant", email="fiona@example.com", status="active", age=38),
        ]
        for u in users:
            db.session.add(u)
        db.session.commit()

    return app, db, User, UserView


def parse_url_params(url):
    parsed = urlparse(url)
    return parse_qs(parsed.query)


def run_tests():
    print("=" * 80)
    print("开始测试四条链路")
    print("=" * 80)
    print()

    app, db, User, UserView = create_app()
    client = app.test_client()

    with app.app_context():
        view = UserView(User, db.session)
        view._refresh_cache()
        
        name_idx = view.get_filter_index("name")
        status_idx = view.get_filter_index("status")
        age_idx = view.get_filter_index("age")
        
        print("筛选器索引 (SQLAlchemy 后端中每列有多个筛选器操作):")
        print(f"  name 列第一个筛选器索引: {name_idx}")
        print(f"  status 列第一个筛选器索引: {status_idx}")
        print(f"  age 列第一个筛选器索引: {age_idx}")
        print()
        print("URL 参数格式: flt{pos}_{idx}=value")
        print("  - pos: 筛选条件在列表中的位置 (从 0 开始)")
        print("  - idx: 筛选器在 _filters 列表中的索引")
        print()
        print(f"示例: flt0_{status_idx}=active 表示:")
        print("  - 第 0 个筛选条件 (pos=0)")
        print(f"  - 使用索引为 {status_idx} 的筛选器 (idx={status_idx}, 即 status 列)")
        print("  - 值为 'active'")
        print()

    print("=" * 80)
    print("链路 1: 详情页回列表 - 筛选条件保留")
    print("=" * 80)
    print()
    
    test_url = f"/admin/user/test-preserved-url/?search=john&flt0_{status_idx}=active&page=1"
    print(f"请求 URL: {test_url}")
    print()
    
    response = client.get(test_url)
    data = json.loads(response.data.decode('utf-8'))
    
    print("实际输出:")
    print(f"  当前 page: {data.get('page')}")
    print(f"  当前 sort: {data.get('sort')}")
    print(f"  当前 sort_desc: {data.get('sort_desc')}")
    print(f"  当前 search: {data.get('search')}")
    print(f"  当前 filters: {data.get('filters')}")
    print(f"  保留的 URL: {data.get('preserved_url')}")
    print()
    
    preserved_params = parse_url_params(data.get('preserved_url', ''))
    print("保留的 URL 参数解析:")
    for key, values in preserved_params.items():
        for val in values:
            print(f"  {key}={val}")
    print()
    
    search_ok = "search" in preserved_params and "john" in preserved_params["search"]
    
    filter_found = False
    filter_value = None
    for key in preserved_params:
        if key.startswith("flt") and key.endswith(f"_{status_idx}"):
            filter_found = True
            filter_value = preserved_params[key][0]
            break
    
    page_ok = "page" in preserved_params and "1" in preserved_params["page"]
    
    print("验证结果:")
    print(f"  - search='john' 保留: {search_ok}")
    print(f"  - status='active' 筛选条件保留: {filter_found and filter_value == 'active'}")
    print(f"  - page=1 保留: {page_ok}")
    print()
    
    assert search_ok, f"search 未保留: {preserved_params}"
    assert filter_found and filter_value == 'active', f"筛选条件未保留: {preserved_params}"
    assert page_ok, f"page 未保留: {preserved_params}"
    
    print("[OK] 链路 1 验证通过: 详情页回列表时所有筛选条件保留")
    print()

    print("=" * 80)
    print("链路 2: 分页 - 翻页后条件不丢")
    print("=" * 80)
    print()
    
    url_page_1 = f"/admin/user/test-generate-url/?filters=status:active&search=john&page=1&sort=0"
    url_page_2 = f"/admin/user/test-generate-url/?filters=status:active&search=john&page=2&sort=0"
    
    print(f"生成第 1 页 URL: GET {url_page_1}")
    response_p1 = client.get(url_page_1)
    data_p1 = json.loads(response_p1.data.decode('utf-8'))
    generated_p1 = data_p1.get('generated_url', '')
    params_p1 = parse_url_params(generated_p1)
    
    print(f"生成第 2 页 URL: GET {url_page_2}")
    response_p2 = client.get(url_page_2)
    data_p2 = json.loads(response_p2.data.decode('utf-8'))
    generated_p2 = data_p2.get('generated_url', '')
    params_p2 = parse_url_params(generated_p2)
    
    print()
    print("实际输出:")
    print(f"  第 1 页 URL: {generated_p1}")
    print(f"  第 2 页 URL: {generated_p2}")
    print()
    
    print("第 1 页参数:")
    for key, values in params_p1.items():
        for val in values:
            print(f"  {key}={val}")
    print()
    
    print("第 2 页参数:")
    for key, values in params_p2.items():
        for val in values:
            print(f"  {key}={val}")
    print()
    
    search_p1 = params_p1.get("search", [""])[0]
    search_p2 = params_p2.get("search", [""])[0]
    
    filter_p1_key = None
    filter_p1_value = None
    for key in params_p1:
        if key.startswith("flt") and key.endswith(f"_{status_idx}"):
            filter_p1_key = key
            filter_p1_value = params_p1[key][0]
            break
    
    filter_p2_key = None
    filter_p2_value = None
    for key in params_p2:
        if key.startswith("flt") and key.endswith(f"_{status_idx}"):
            filter_p2_key = key
            filter_p2_value = params_p2[key][0]
            break
    
    page_p1 = params_p1.get("page", [""])[0]
    page_p2 = params_p2.get("page", [""])[0]
    
    print("验证结果:")
    print(f"  - search='john' 两页相同: {search_p1 == search_p2 == 'john'}")
    print(f"  - status='active' 筛选条件两页相同: {filter_p1_value == filter_p2_value == 'active'}")
    print(f"  - page 不同 (1 vs 2): {page_p1 == '1' and page_p2 == '2'}")
    print()
    
    assert search_p1 == search_p2 == 'john', f"search 不一致: {search_p1} vs {search_p2}"
    assert filter_p1_value == filter_p2_value == 'active', f"筛选条件不一致: {filter_p1_value} vs {filter_p2_value}"
    assert page_p1 == '1' and page_p2 == '2', f"page 不正确: {page_p1} vs {page_p2}"
    
    print("[OK] 链路 2 验证通过: 翻页时筛选条件保留，只有 page 改变")
    print()

    print("=" * 80)
    print("链路 3: 排序 - 切排序后条件不丢")
    print("=" * 80)
    print()
    
    url_asc = f"/admin/user/test-generate-url/?filters=status:active&search=john&sort=0"
    url_desc = f"/admin/user/test-generate-url/?filters=status:active&search=john&sort=0&desc=1"
    
    print(f"生成升序 URL: GET {url_asc}")
    response_asc = client.get(url_asc)
    data_asc = json.loads(response_asc.data.decode('utf-8'))
    generated_asc = data_asc.get('generated_url', '')
    params_asc = parse_url_params(generated_asc)
    
    print(f"生成降序 URL: GET {url_desc}")
    response_desc = client.get(url_desc)
    data_desc = json.loads(response_desc.data.decode('utf-8'))
    generated_desc = data_desc.get('generated_url', '')
    params_desc = parse_url_params(generated_desc)
    
    print()
    print("实际输出:")
    print(f"  升序 URL: {generated_asc}")
    print(f"  降序 URL: {generated_desc}")
    print()
    
    print("升序参数:")
    for key, values in params_asc.items():
        for val in values:
            print(f"  {key}={val}")
    print()
    
    print("降序参数:")
    for key, values in params_desc.items():
        for val in values:
            print(f"  {key}={val}")
    print()
    
    search_asc = params_asc.get("search", [""])[0]
    search_desc = params_desc.get("search", [""])[0]
    
    filter_asc_key = None
    filter_asc_value = None
    for key in params_asc:
        if key.startswith("flt") and key.endswith(f"_{status_idx}"):
            filter_asc_key = key
            filter_asc_value = params_asc[key][0]
            break
    
    filter_desc_key = None
    filter_desc_value = None
    for key in params_desc:
        if key.startswith("flt") and key.endswith(f"_{status_idx}"):
            filter_desc_key = key
            filter_desc_value = params_desc[key][0]
            break
    
    desc_asc = params_asc.get("desc", ["未设置"])[0] if "desc" in params_asc else "未设置"
    desc_desc = params_desc.get("desc", [""])[0]
    
    print("验证结果:")
    print(f"  - search='john' 两种排序相同: {search_asc == search_desc == 'john'}")
    print(f"  - status='active' 筛选条件两种排序相同: {filter_asc_value == filter_desc_value == 'active'}")
    print(f"  - desc 参数不同 (升序无/未设置 vs 降序=1): {desc_asc != '1' and desc_desc == '1'}")
    print()
    
    assert search_asc == search_desc == 'john', f"search 不一致: {search_asc} vs {search_desc}"
    assert filter_asc_value == filter_desc_value == 'active', f"筛选条件不一致: {filter_asc_value} vs {filter_desc_value}"
    assert desc_asc != '1' and desc_desc == '1', f"desc 不正确: {desc_asc} vs {desc_desc}"
    
    print("[OK] 链路 3 验证通过: 改变排序时筛选条件保留，只有 sort/desc 改变")
    print()

    print("=" * 80)
    print("链路 4: 批量操作 - return_url 包含筛选条件")
    print("=" * 80)
    print()
    
    test_url = f"/admin/user/test-preserved-url/?search=batch_test&flt0_{name_idx}=filter_value&page=3"
    print(f"模拟批量操作前的列表页 URL: {test_url}")
    print()
    
    response = client.get(test_url)
    data = json.loads(response.data.decode('utf-8'))
    
    print("实际输出:")
    print(f"  当前 page: {data.get('page')}")
    print(f"  当前 search: {data.get('search')}")
    print(f"  当前 filters: {data.get('filters')}")
    print(f"  保留的 URL (用于 return_url): {data.get('preserved_url')}")
    print()
    
    preserved_params = parse_url_params(data.get('preserved_url', ''))
    print("保留的 URL 参数解析:")
    for key, values in preserved_params.items():
        for val in values:
            print(f"  {key}={val}")
    print()
    
    search_ok = "search" in preserved_params and "batch_test" in preserved_params["search"]
    
    filter_found = False
    filter_value = None
    for key in preserved_params:
        if key.startswith("flt") and key.endswith(f"_{name_idx}"):
            filter_found = True
            filter_value = preserved_params[key][0]
            break
    
    page_ok = "page" in preserved_params and "3" in preserved_params["page"]
    
    print("验证结果:")
    print(f"  - search='batch_test' 保留: {search_ok}")
    print(f"  - name='filter_value' 筛选条件保留: {filter_found and filter_value == 'filter_value'}")
    print(f"  - page=3 保留: {page_ok}")
    print()
    
    assert search_ok, f"search 未保留: {preserved_params}"
    assert filter_found and filter_value == 'filter_value', f"筛选条件未保留: {preserved_params}"
    assert page_ok, f"page 未保留: {preserved_params}"
    
    print("[OK] 链路 4 验证通过: 批量操作的 return_url 包含所有筛选条件")
    print()

    print("=" * 80)
    print("测试结果汇总")
    print("=" * 80)
    print()
    print("[OK] 链路 1: 详情页回列表 - 筛选条件保留")
    print("[OK] 链路 2: 分页 - 翻页后条件不丢")
    print("[OK] 链路 3: 排序 - 切排序后条件不丢")
    print("[OK] 链路 4: 批量操作 - return_url 包含筛选条件")
    print()
    print("=" * 80)
    print("[OK] 所有四条链路验证通过！")
    print("=" * 80)
    print()
    print("技术说明:")
    print()
    print("1. 筛选器索引机制:")
    print("   - 在 SQLAlchemy 后端中，每个列名对应多个筛选器操作")
    print(f"   - 例如 status 列有多个筛选器，第一个筛选器索引为 {status_idx}")
    print("   - get_filter_index(column_name) 返回该列第一个筛选器的索引")
    print()
    print("2. URL 参数格式:")
    print("   - flt{pos}_{idx}=value")
    print("   - pos: 筛选条件在列表中的位置 (从 0 开始)")
    print("   - idx: 筛选器在 _filters 列表中的索引")
    print()
    print("3. 核心 API:")
    print("   - get_list_url_for_filters(): 生成预筛选 URL")
    print("   - get_preserved_list_url(): 获取当前状态的 URL (用于 return_url)")
    print("   - ViewArgs.clone(): 分页/排序时保留筛选条件的核心机制")
    print()
    
    return True


if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
