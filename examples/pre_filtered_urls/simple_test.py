# -*- coding: utf-8 -*-
"""
简化版测试脚本：验证预筛选 URL 功能

运行方式：
    python simple_test.py
"""

import sys
import os
import codecs

sys.stdout = codecs.getwriter('utf-8')(sys.stdout.detach())
sys.stderr = codecs.getwriter('utf-8')(sys.stderr.detach())

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from flask import Flask
from flask_admin import Admin
from flask_admin.contrib.sqla import ModelView
from flask_sqlalchemy import SQLAlchemy
from urllib.parse import urlparse, parse_qs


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

    admin = Admin(app, name="Test")
    user_view = UserView(User, db, name="User")
    admin.add_view(user_view)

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

    return app, db, User, user_view


def parse_url_params(url):
    parsed = urlparse(url)
    return parse_qs(parsed.query)


def find_filter_param(params, filter_index):
    """查找指定筛选器索引的 URL 参数"""
    for key in params:
        if key.startswith("flt") and key.endswith(f"_{filter_index}"):
            return key, params[key][0]
    return None, None


def run_tests():
    print("=" * 80)
    print("开始测试预筛选 URL 功能")
    print("=" * 80)
    print()

    app, db, User, view = create_app()
    
    test_results = []

    with app.app_context():
        name_idx = view.get_filter_index("name")
        status_idx = view.get_filter_index("status")
        age_idx = view.get_filter_index("age")
        
        print("筛选器索引:")
        print(f"  name: {name_idx}")
        print(f"  status: {status_idx}")
        print(f"  age: {age_idx}")
        print()

    print("=" * 80)
    print("测试 1: 基础 API 方法测试")
    print("=" * 80)
    print()

    with app.app_context():
        print("测试 1.1: get_filter_index()")
        
        assert status_idx is not None, f"期望找到 'status' 列的筛选器，实际返回 None"
        assert status_idx >= 0, f"期望有效索引，实际 {status_idx}"
        print(f"  [OK] 'status' 列的筛选器索引: {status_idx}")
        
        assert name_idx is not None, f"期望找到 'name' 列的筛选器，实际返回 None"
        print(f"  [OK] 'name' 列的筛选器索引: {name_idx}")
        
        idx_nonexistent = view.get_filter_index("nonexistent")
        assert idx_nonexistent is None, f"期望 None，实际 {idx_nonexistent}"
        print(f"  [OK] 不存在的列返回 None")
        
        test_results.append(("get_filter_index()", "通过"))

    print()
    print("测试 1.2: get_list_url_for_filters()")
    
    with app.test_request_context():
        url = view.get_list_url_for_filters(
            filters=[("status", "active")],
            search="john",
        )
        params = parse_url_params(url)
        print(f"  生成的 URL: {url}")
        print(f"  解析的参数: {params}")
        
        filter_key, filter_value = find_filter_param(params, status_idx)
        assert filter_key is not None, f"URL 中缺少 status 筛选条件: {url}"
        assert filter_value == "active"
        assert "search" in params
        assert params["search"][0] == "john"
        print(f"  [OK] 筛选参数: {filter_key}={filter_value}")
        print(f"  [OK] 搜索参数: search={params['search'][0]}")
        
        url2 = view.get_list_url_for_filters(
            filters=[("status", "active"), ("name", "test")],
            page=1,
            sort=0,
            sort_desc=True,
            page_size=50,
            extra_args={"custom": "value"},
        )
        params2 = parse_url_params(url2)
        print(f"  带分页排序的 URL: {url2}")
        print(f"  解析的参数: {params2}")
        
        assert "page" in params2 and params2["page"][0] == "1"
        assert "sort" in params2 and params2["sort"][0] == "0"
        assert "desc" in params2 and params2["desc"][0] == "1"
        assert "page_size" in params2 and params2["page_size"][0] == "50"
        
        filter_key1, filter_value1 = find_filter_param(params2, status_idx)
        filter_key2, filter_value2 = find_filter_param(params2, name_idx)
        assert filter_key1 is not None and filter_value1 == "active"
        assert filter_key2 is not None and filter_value2 == "test"
        assert "custom" in params2 and params2["custom"][0] == "value"
        
        print(f"  [OK] 分页参数: page={params2['page'][0]}")
        print(f"  [OK] 排序参数: sort={params2['sort'][0]}, desc={params2['desc'][0]}")
        print(f"  [OK] 页面大小: page_size={params2['page_size'][0]}")
        print(f"  [OK] 筛选参数 1: {filter_key1}={filter_value1}")
        print(f"  [OK] 筛选参数 2: {filter_key2}={filter_value2}")
        print(f"  [OK] 额外参数: custom={params2['custom'][0]}")
        
        test_results.append(("get_list_url_for_filters()", "通过"))

    print()
    print("测试 1.3: get_filter_url_parameter()")
    
    with app.app_context():
        params_dict = view.get_filter_url_parameter(status_idx, "test_value")
        print(f"  筛选器 {status_idx} 的参数: {params_dict}")
        
        assert len(params_dict) == 1
        key = list(params_dict.keys())[0]
        assert key.endswith(f"_{status_idx}")
        assert params_dict[key] == "test_value"
        print(f"  [OK] 正确: {params_dict}")
        
        test_results.append(("get_filter_url_parameter()", "通过"))

    print()
    print("=" * 80)
    print("测试 2: 列表页参数解析")
    print("=" * 80)
    print()

    print("测试 2.1: 解析带筛选条件的 URL")
    
    with app.test_request_context(
        f"/admin/user/?search=john&flt0_{status_idx}=active&page=1&sort=0"
    ):
        view_args = view._get_list_extra_args()
        print(f"  解析的 ViewArgs:")
        print(f"    page: {view_args.page}")
        print(f"    sort: {view_args.sort}")
        print(f"    sort_desc: {view_args.sort_desc}")
        print(f"    search: {view_args.search}")
        print(f"    filters: {view_args.filters}")
        
        assert view_args.page == 1
        assert view_args.sort == 0
        assert view_args.search == "john"
        assert view_args.filters is not None
        assert len(view_args.filters) == 1
        assert view_args.filters[0][0] == 0
        assert view_args.filters[0][1] == "Status"
        assert view_args.filters[0][2] == "active"
        
        print(f"  [OK] 所有参数正确解析")
        test_results.append(("列表页参数解析", "通过"))

    print()
    print("测试 2.2: get_preserved_list_url()")
    
    with app.test_request_context(
        f"/admin/user/?search=test&flt0_{status_idx}=active&page=2&sort=0&desc=1&custom=extra"
    ):
        url = view.get_preserved_list_url()
        params = parse_url_params(url)
        print(f"  保留的 URL: {url}")
        print(f"  解析的参数: {params}")
        
        assert "search" in params and params["search"][0] == "test"
        
        filter_key, filter_value = find_filter_param(params, status_idx)
        assert filter_key is not None and filter_value == "active"
        
        assert "page" in params and params["page"][0] == "2"
        assert "sort" in params and params["sort"][0] == "0"
        assert "desc" in params and params["desc"][0] == "1"
        assert "custom" in params and params["custom"][0] == "extra"
        
        print(f"  [OK] 所有参数都正确保留")
        test_results.append(("get_preserved_list_url()", "通过"))

    print()
    print("=" * 80)
    print("测试 3: 四条链路测试")
    print("=" * 80)
    print()

    print("链路 1: 详情页回列表 - 筛选条件保留")
    print("-" * 60)
    
    with app.test_request_context(
        f"/admin/user/?search=john&flt0_{status_idx}=active&page=1"
    ):
        preserved_url = view.get_preserved_list_url()
        params = parse_url_params(preserved_url)
        
        print(f"  列表页 URL (带筛选): /admin/user/?search=john&flt0_{status_idx}=active&page=1")
        print(f"  详情页返回 URL: {preserved_url}")
        print(f"  验证筛选条件保留:")
        
        search_ok = "search" in params and params["search"][0] == "john"
        filter_key, filter_value = find_filter_param(params, status_idx)
        filter_ok = filter_key is not None and filter_value == "active"
        page_ok = "page" in params and params["page"][0] == "1"
        
        print(f"    - search='john': {search_ok}")
        print(f"    - {filter_key}='active': {filter_ok}")
        print(f"    - page=1: {page_ok}")
        
        assert search_ok
        assert filter_ok
        assert page_ok
        
        print(f"  [OK] 详情页回列表时所有筛选条件保留")
        test_results.append(("链路1: 详情页回列表", "通过"))

    print()
    print("链路 2: 分页 - 翻页后条件不丢")
    print("-" * 60)
    
    with app.test_request_context():
        original_url = view.get_list_url_for_filters(
            filters=[("status", "active")],
            search="john",
            page=0,
            sort=0,
        )
        original_params = parse_url_params(original_url)
        
        next_page_url = view.get_list_url_for_filters(
            filters=[("status", "active")],
            search="john",
            page=1,
            sort=0,
        )
        next_params = parse_url_params(next_page_url)
        
        print(f"  第 0 页 URL: {original_url}")
        print(f"  第 1 页 URL: {next_page_url}")
        print()
        print(f"  验证筛选条件在分页时保留:")
        print(f"    第 0 页:")
        
        orig_filter_key, orig_filter_value = find_filter_param(original_params, status_idx)
        orig_search = original_params.get("search", ["N/A"])[0]
        orig_page = original_params.get("page", ["N/A"])[0]
        
        print(f"      - {orig_filter_key}={orig_filter_value}")
        print(f"      - search={orig_search}")
        print(f"      - page={orig_page}")
        print(f"    第 1 页:")
        
        next_filter_key, next_filter_value = find_filter_param(next_params, status_idx)
        next_search = next_params.get("search", ["N/A"])[0]
        next_page = next_params.get("page", ["N/A"])[0]
        
        print(f"      - {next_filter_key}={next_filter_value}")
        print(f"      - search={next_search}")
        print(f"      - page={next_page}")
        
        assert orig_filter_value == next_filter_value
        assert orig_search == next_search
        assert orig_page == "0"
        assert next_page == "1"
        
        print()
        print(f"  [OK] 分页时筛选条件和搜索词保留，只有 page 改变")
        test_results.append(("链路2: 分页", "通过"))

    print()
    print("链路 3: 排序 - 切排序后条件不丢")
    print("-" * 60)
    
    with app.test_request_context():
        asc_url = view.get_list_url_for_filters(
            filters=[("status", "active")],
            search="john",
            sort=0,
            sort_desc=False,
        )
        asc_params = parse_url_params(asc_url)
        
        desc_url = view.get_list_url_for_filters(
            filters=[("status", "active")],
            search="john",
            sort=0,
            sort_desc=True,
        )
        desc_params = parse_url_params(desc_url)
        
        print(f"  升序 URL: {asc_url}")
        print(f"  降序 URL: {desc_url}")
        print()
        print(f"  验证筛选条件在排序时保留:")
        print(f"    升序:")
        
        asc_filter_key, asc_filter_value = find_filter_param(asc_params, status_idx)
        asc_search = asc_params.get("search", ["N/A"])[0]
        asc_desc = asc_params.get("desc", ["N/A"])[0] if "desc" in asc_params else "未设置"
        
        print(f"      - {asc_filter_key}={asc_filter_value}")
        print(f"      - search={asc_search}")
        print(f"      - desc={asc_desc}")
        print(f"    降序:")
        
        desc_filter_key, desc_filter_value = find_filter_param(desc_params, status_idx)
        desc_search = desc_params.get("search", ["N/A"])[0]
        desc_desc = desc_params.get("desc", ["N/A"])[0]
        
        print(f"      - {desc_filter_key}={desc_filter_value}")
        print(f"      - search={desc_search}")
        print(f"      - desc={desc_desc}")
        
        assert asc_filter_value == desc_filter_value
        assert asc_search == desc_search
        assert "desc" not in asc_params or asc_params["desc"][0] != "1"
        assert desc_params["desc"][0] == "1"
        
        print()
        print(f"  [OK] 排序时筛选条件和搜索词保留，只有 sort/desc 改变")
        test_results.append(("链路3: 排序", "通过"))

    print()
    print("链路 4: 批量操作 - 验证 return_url 包含筛选条件")
    print("-" * 60)
    
    with app.test_request_context(
        f"/admin/user/?search=batch_test&flt0_{name_idx}=filter_value&page=3"
    ):
        preserved_url = view.get_preserved_list_url()
        params = parse_url_params(preserved_url)
        
        print(f"  批量操作前的列表页 URL: /admin/user/?search=batch_test&flt0_{name_idx}=filter_value&page=3")
        print(f"  批量操作后的 return_url: {preserved_url}")
        print()
        print(f"  验证筛选条件在批量操作后保留:")
        
        search_ok = "search" in params and params["search"][0] == "batch_test"
        
        filter_key, filter_value = find_filter_param(params, name_idx)
        filter_ok = filter_key is not None and filter_value == "filter_value"
        
        page_ok = "page" in params and params["page"][0] == "3"
        
        print(f"    - search='batch_test': {search_ok}")
        print(f"    - {filter_key}='filter_value': {filter_ok}")
        print(f"    - page=3: {page_ok}")
        
        assert search_ok
        assert filter_ok
        assert page_ok
        
        print()
        print(f"  [OK] 批量操作的 return_url 包含所有筛选条件")
        test_results.append(("链路4: 批量操作", "通过"))

    print()
    print("=" * 80)
    print("测试 4: ViewArgs.clone() 验证 (筛选条件持久化的核心机制)")
    print("=" * 80)
    print()

    from flask_admin.model.base import ViewArgs

    original_filters = [(0, "name", "test"), (1, "status", "active")]
    view_args = ViewArgs(
        page=1,
        sort=0,
        sort_desc=1,
        search="test",
        filters=original_filters,
        extra_args={"custom": "value"},
    )

    cloned = view_args.clone(page=2)

    print(f"  原始 ViewArgs:")
    print(f"    page: {view_args.page}")
    print(f"    sort: {view_args.sort}")
    print(f"    sort_desc: {view_args.sort_desc}")
    print(f"    search: {view_args.search}")
    print(f"    filters: {view_args.filters}")
    print(f"    extra_args: {view_args.extra_args}")
    print()
    print(f"  克隆后的 ViewArgs (page=2):")
    print(f"    page: {cloned.page}")
    print(f"    sort: {cloned.sort}")
    print(f"    sort_desc: {cloned.sort_desc}")
    print(f"    search: {cloned.search}")
    print(f"    filters: {cloned.filters}")
    print(f"    extra_args: {cloned.extra_args}")
    print()
    print(f"  验证:")
    print(f"    - page 改变: {cloned.page == 2}")
    print(f"    - sort 保留: {cloned.sort == 0}")
    print(f"    - sort_desc 保留: {cloned.sort_desc == True}")
    print(f"    - search 保留: {cloned.search == 'test'}")
    print(f"    - filters 保留: {cloned.filters == original_filters}")
    print(f"    - extra_args 保留: {cloned.extra_args == {'custom': 'value'}}")

    assert cloned.page == 2
    assert cloned.sort == 0
    assert cloned.sort_desc == True
    assert cloned.search == "test"
    assert cloned.filters == original_filters
    assert cloned.extra_args == {"custom": "value"}

    print()
    print(f"  [OK] ViewArgs.clone() 正确保留所有筛选条件")
    test_results.append(("ViewArgs.clone()", "通过"))

    print()
    print("=" * 80)
    print("测试结果汇总")
    print("=" * 80)
    print()

    all_passed = True
    for test_name, result in test_results:
        status = "[OK] 通过" if result == "通过" else "[FAIL] 失败"
        print(f"  {test_name}: {status}")
        if result != "通过":
            all_passed = False

    print()
    if all_passed:
        print("=" * 80)
        print("[OK] 所有测试通过！")
        print("=" * 80)
        print()
        print("验证的功能:")
        print("  1. get_filter_index() - 获取筛选器索引")
        print("  2. get_list_url_for_filters() - 生成预筛选 URL")
        print("  3. get_filter_url_parameter() - 获取筛选器 URL 参数")
        print("  4. get_preserved_list_url() - 获取当前状态的 URL")
        print("  5. 列表页参数解析 - 正确解析 URL 参数")
        print("  6. ViewArgs.clone() - 正确保留筛选条件")
        print()
        print("验证的四条链路:")
        print("  1. 详情页回列表 - 所有筛选条件保留")
        print("  2. 分页 - 翻页时筛选条件不丢失")
        print("  3. 排序 - 改变排序时筛选条件不丢失")
        print("  4. 批量操作 - return_url 包含所有筛选条件")
        print()
        print("URL 参数格式:")
        print("  flt{pos}_{idx}=value")
        print("  - pos: 筛选条件在列表中的位置 (从 0 开始)")
        print("  - idx: 筛选器在 _filters 列表中的索引")
        print()
        print("示例:")
        print(f"  flt0_{status_idx}=active 表示:")
        print("    - 第 0 个筛选条件 (pos=0)")
        print(f"    - 使用索引为 {status_idx} 的筛选器 (idx={status_idx}, 即 status 列)")
        print("    - 值为 'active'")
        print()
        return True
    else:
        print("[FAIL] 部分测试失败！")
        return False


if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
