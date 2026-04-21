"""
简单验证脚本：检查新增代码的语法和基本逻辑
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

print("=" * 80)
print("步骤 1: 检查语法 - 导入 flask_admin.model.base 模块")
print("=" * 80)

try:
    from flask_admin.model import base
    print("✓ flask_admin.model.base 模块导入成功")
    print(f"  ViewArgs 类: {base.ViewArgs}")
    print(f"  BaseModelView 类: {base.BaseModelView}")
except Exception as e:
    print(f"✗ 导入失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print()
print("=" * 80)
print("步骤 2: 检查新增的方法是否存在")
print("=" * 80)

new_methods = [
    'get_filter_index',
    'get_list_url_for_filters',
    'get_preserved_list_url',
    'get_filter_url_parameter',
]

for method in new_methods:
    if hasattr(base.BaseModelView, method):
        print(f"✓ {method} 方法存在")
    else:
        print(f"✗ {method} 方法不存在")
        sys.exit(1)

print()
print("=" * 80)
print("步骤 3: 检查 ViewArgs.clone() 方法")
print("=" * 80)

original_filters = [(0, "name", "test"), (1, "status", "active")]
view_args = base.ViewArgs(
    page=1,
    sort=0,
    sort_desc=1,
    search="test",
    filters=original_filters,
    extra_args={"custom": "value"},
)

cloned = view_args.clone(page=2)

assert cloned.page == 2, f"期望 page=2，实际 {cloned.page}"
assert cloned.sort == 0, f"期望 sort=0，实际 {cloned.sort}"
assert cloned.sort_desc is True, f"期望 sort_desc=True，实际 {cloned.sort_desc}"
assert cloned.search == "test", f"期望 search='test'，实际 {cloned.search}"
assert cloned.filters == original_filters, f"筛选条件不匹配"
assert cloned.extra_args == {"custom": "value"}, f"额外参数不匹配"

print("✓ ViewArgs.clone() 正确保留所有筛选条件")
print(f"  原始 page: {view_args.page} -> 克隆后 page: {cloned.page}")
print(f"  筛选条件保留: {cloned.filters == original_filters}")

print()
print("=" * 80)
print("步骤 4: 检查 Flask 集成")
print("=" * 80)

try:
    from flask import Flask
    from flask_admin import Admin
    from flask_admin.model import filters as model_filters
    
    class SimpleFilter(model_filters.BaseFilter):
        def __init__(self, name):
            super().__init__(name)
        
        def apply(self, query, value):
            return query
        
        def operation(self):
            return "equals"
    
    class MockModelView(base.BaseModelView):
        def __init__(self, model, **kwargs):
            for k, v in kwargs.items():
                setattr(self, k, v)
            super().__init__(model)
        
        def get_pk_value(self, model):
            return getattr(model, 'id', None)
        
        def scaffold_list_columns(self):
            return ["name", "status", "age"]
        
        def init_search(self):
            return bool(self.column_searchable_list)
        
        def scaffold_filters(self, name):
            return [SimpleFilter(name)]
        
        def scaffold_sortable_columns(self):
            return ["name", "status", "age"]
        
        def scaffold_form(self):
            from wtforms import Form, StringField
            class TestForm(Form):
                name = StringField()
            return TestForm
        
        def get_list(self, page, sort_field, sort_desc, search, filters, page_size=None):
            return 0, []
        
        def get_one(self, id):
            return None
        
        def create_model(self, form):
            return True
        
        def update_model(self, form, model):
            return True
        
        def delete_model(self, model):
            return True
    
    class MockModel:
        id = 1
        name = "test"
    
    app = Flask(__name__)
    app.config["SECRET_KEY"] = "test"
    admin = Admin(app)
    
    view = MockModelView(
        MockModel,
        column_filters=["name", "status", "age"],
        column_searchable_list=["name"],
    )
    admin.add_view(view)
    
    print("✓ Flask 集成成功")
    print(f"  视图已添加到 admin: {view}")
    
    print()
    print("=" * 80)
    print("步骤 5: 测试 get_filter_index() 方法")
    print("=" * 80)
    
    idx = view.get_filter_index("name")
    assert idx == 0, f"期望 0，实际 {idx}"
    print(f"✓ 'name' 列的筛选器索引: {idx}")
    
    idx = view.get_filter_index("status")
    assert idx == 1, f"期望 1，实际 {idx}"
    print(f"✓ 'status' 列的筛选器索引: {idx}")
    
    idx = view.get_filter_index("nonexistent")
    assert idx is None, f"期望 None，实际 {idx}"
    print(f"✓ 不存在的列返回 None")
    
    print()
    print("=" * 80)
    print("步骤 6: 测试 get_filter_url_parameter() 方法")
    print("=" * 80)
    
    params = view.get_filter_url_parameter(0, "test_value")
    print(f"  筛选器 0 的参数: {params}")
    assert "flt0_0" in params, f"期望 'flt0_0' 在参数中，实际 {params}"
    assert params["flt0_0"] == "test_value", f"期望 value='test_value'，实际 {params['flt0_0']}"
    print("✓ get_filter_url_parameter() 正确")
    
    invalid_params = view.get_filter_url_parameter(999, "test")
    assert invalid_params == {}, f"期望空字典，实际 {invalid_params}"
    print("✓ 无效索引返回空字典")
    
    print()
    print("=" * 80)
    print("步骤 7: 测试 get_list_url_for_filters() 方法")
    print("=" * 80)
    
    with app.test_request_context():
        print("  场景 7.1: 使用列名")
        url = view.get_list_url_for_filters(
            filters=[("status", "active")],
            search="john",
        )
        print(f"  生成的 URL: {url}")
        assert "flt0_1=active" in url, f"URL 中缺少筛选条件: {url}"
        assert "search=john" in url, f"URL 中缺少搜索条件: {url}"
        print("  ✓ 正确")
        
        print()
        print("  场景 7.2: 使用索引")
        url = view.get_list_url_for_filters(
            filters=[(0, "index_test")],
        )
        print(f"  生成的 URL: {url}")
        assert "flt0_0=index_test" in url, f"URL 中缺少筛选条件: {url}"
        print("  ✓ 正确")
        
        print()
        print("  场景 7.3: 多个筛选条件和分页排序")
        url = view.get_list_url_for_filters(
            filters=[("name", "test"), ("status", "active")],
            page=1,
            sort=0,
            sort_desc=True,
            page_size=50,
            extra_args={"custom": "value"},
        )
        print(f"  生成的 URL: {url}")
        assert "page=1" in url
        assert "sort=0" in url
        assert "desc=1" in url
        assert "page_size=50" in url
        assert "flt0_0=test" in url
        assert "flt1_1=active" in url
        assert "custom=value" in url
        print("  ✓ 正确")
    
    print()
    print("=" * 80)
    print("步骤 8: 测试 get_preserved_list_url() 方法")
    print("=" * 80)
    
    with app.test_request_context(
        "/admin/mockmodel/?page=2&sort=1&desc=1&search=test&flt0_0=value1&flt1_1=value2&custom=extra"
    ):
        url = view.get_preserved_list_url()
        print(f"  保留的 URL: {url}")
        assert "page=2" in url
        assert "sort=1" in url
        assert "desc=1" in url
        assert "search=test" in url
        assert "flt0_0=value1" in url
        assert "flt1_1=value2" in url
        assert "custom=extra" in url
        print("✓ get_preserved_list_url() 正确保留所有参数")
    
except Exception as e:
    print(f"✗ 测试失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print()
print("=" * 80)
print("所有验证通过！")
print("=" * 80)
print()
print("新增的 API 方法:")
print("  1. get_filter_index(column_name, operation=None)")
print("  2. get_list_url_for_filters(filters, search, page, sort, sort_desc, page_size, extra_args)")
print("  3. get_preserved_list_url()")
print("  4. get_filter_url_parameter(filter_index, value)")
print()
print("验证的功能:")
print("  ✓ ViewArgs.clone() 保留筛选条件")
print("  ✓ get_filter_index() 正确获取筛选器索引")
print("  ✓ get_filter_url_parameter() 正确获取 URL 参数")
print("  ✓ get_list_url_for_filters() 正确生成筛选 URL")
print("  ✓ get_preserved_list_url() 正确保留当前状态")
print()
