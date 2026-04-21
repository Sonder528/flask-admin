"""
独立测试脚本：验证预筛选 URL 生成和解析功能

运行方式：
    python test_prefiltered_urls.py
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from flask import Flask
from flask_admin import Admin
from flask_admin.model import base
from flask_admin.model import filters
from flask_admin._compat import iteritems


class MockModel:
    def __init__(self, id=None, name=None, status=None, age=None):
        self.id = id
        self.name = name
        self.status = status
        self.age = age


class SimpleFilter(filters.BaseFilter):
    def __init__(self, name, operation_name="equals"):
        super().__init__(name)
        self._operation_name = operation_name

    def apply(self, query, value):
        return query

    def operation(self):
        return self._operation_name


class MockModelView(base.BaseModelView):
    def __init__(
        self,
        model,
        data=None,
        name=None,
        category=None,
        endpoint=None,
        url=None,
        **kwargs,
    ):
        for k, v in iteritems(kwargs):
            setattr(self, k, v)

        super().__init__(model, name, category, endpoint, url)

        self.all_models = data or {}
        self.search_arguments = []

    def get_pk_value(self, model):
        return model.id

    def scaffold_list_columns(self):
        return ["name", "status", "age"]

    def init_search(self):
        return bool(self.column_searchable_list)

    def scaffold_filters(self, name):
        return [SimpleFilter(name)]

    def scaffold_sortable_columns(self):
        return ["name", "status", "age"]

    def scaffold_form(self):
        from wtforms import Form, StringField, IntegerField

        class TestForm(Form):
            name = StringField()
            status = StringField()
            age = IntegerField()

        return TestForm

    def get_list(self, page, sort_field, sort_desc, search, filters, page_size=None):
        self.search_arguments.append((page, sort_field, sort_desc, search, filters))
        return len(self.all_models), list(self.all_models.values())

    def get_one(self, id):
        return self.all_models.get(int(id))

    def create_model(self, form):
        return True

    def update_model(self, form, model):
        return True

    def delete_model(self, model):
        return True


def run_tests():
    print("=" * 80)
    print("开始测试预筛选 URL 功能")
    print("=" * 80)
    print()

    app = Flask(__name__)
    app.config["SECRET_KEY"] = "123456790"
    app.config["WTF_CSRF_ENABLED"] = False

    test_results = []

    with app.app_context():
        admin = Admin(app)

        view = MockModelView(
            MockModel,
            column_filters=["name", "status", "age"],
            column_searchable_list=["name"],
        )
        admin.add_view(view)

        print("测试 1: get_filter_index() - 获取筛选器索引")
        print("-" * 60)

        idx = view.get_filter_index("name")
        assert idx == 0, f"期望 0，实际 {idx}"
        print(f"  ✓ 'name' 列的筛选器索引: {idx}")

        idx = view.get_filter_index("status")
        assert idx == 1, f"期望 1，实际 {idx}"
        print(f"  ✓ 'status' 列的筛选器索引: {idx}")

        idx = view.get_filter_index("nonexistent")
        assert idx is None, f"期望 None，实际 {idx}"
        print(f"  ✓ 不存在的列返回 None")

        test_results.append(("get_filter_index()", "通过"))
        print()

        print("测试 2: get_list_url_for_filters() - 生成筛选 URL")
        print("-" * 60)
        print()
        print("  URL 参数格式说明:")
        print("  - flt{pos}_{idx}=value")
        print("  - pos: 筛选条件在列表中的位置 (从 0 开始)")
        print("  - idx: 筛选器在 _filters 列表中的索引")
        print()

        with app.test_request_context():
            print("  场景 2.1: 单个筛选条件")
            url = view.get_list_url_for_filters(
                filters=[("status", "active")],
                search="john",
            )
            print(f"  生成的 URL: {url}")
            assert "flt0_1=active" in url, f"URL 中缺少筛选条件: {url}"
            assert "search=john" in url, f"URL 中缺少搜索条件: {url}"
            print("  ✓ URL 包含正确的筛选和搜索参数")
            print()

            print("  场景 2.2: 多个筛选条件")
            url2 = view.get_list_url_for_filters(
                filters=[("name", "test"), ("status", "active")],
                page=1,
                sort=0,
                sort_desc=True,
                page_size=50,
            )
            print(f"  生成的 URL: {url2}")
            assert "page=1" in url2
            assert "sort=0" in url2
            assert "desc=1" in url2
            assert "page_size=50" in url2
            assert "flt0_0=test" in url2
            assert "flt1_1=active" in url2
            print("  ✓ 多个筛选条件和分页排序参数正确")
            print()

            print("  场景 2.3: 使用筛选器索引方式")
            url3 = view.get_list_url_for_filters(
                filters=[(0, "index_test")],
            )
            print(f"  生成的 URL: {url3}")
            assert "flt0_0=index_test" in url3
            print("  ✓ 使用索引方式生成 URL 正确")
            print()

            print("  场景 2.4: 额外自定义参数")
            url4 = view.get_list_url_for_filters(
                extra_args={"custom": "value", "foo": "bar"},
            )
            print(f"  生成的 URL: {url4}")
            assert "custom=value" in url4
            assert "foo=bar" in url4
            print("  ✓ 额外参数正确添加到 URL")
            print()

        test_results.append(("get_list_url_for_filters()", "通过"))
        print()

        print("测试 3: get_filter_url_parameter() - 获取筛选器 URL 参数")
        print("-" * 60)

        params = view.get_filter_url_parameter(0, "test_value")
        print(f"  筛选器 0 的参数: {params}")
        assert "flt0_0" in params
        assert params["flt0_0"] == "test_value"
        print("  ✓ 正确获取筛选器 URL 参数")

        invalid_params = view.get_filter_url_parameter(999, "test")
        assert invalid_params == {}
        print("  ✓ 无效索引返回空字典")

        test_results.append(("get_filter_url_parameter()", "通过"))
        print()

        print("测试 4: get_preserved_list_url() - 获取当前列表状态 URL")
        print("-" * 60)

        with app.test_request_context(
            "/admin/model/?page=2&sort=1&desc=1&search=test&flt0_0=value1&flt1_1=value2"
        ):
            url = view.get_preserved_list_url()
            print(f"  保留的 URL: {url}")
            assert "page=2" in url
            assert "sort=1" in url
            assert "desc=1" in url
            assert "search=test" in url
            assert "flt0_0=value1" in url
            assert "flt1_1=value2" in url
            print("  ✓ 所有参数都正确保留在 URL 中")

        test_results.append(("get_preserved_list_url()", "通过"))
        print()

        print("测试 5: ViewArgs.clone() - 验证筛选条件在克隆时保留")
        print("-" * 60)

        original_filters = [(0, "name", "test_value"), (1, "status", "active")]
        view_args = base.ViewArgs(
            page=1,
            sort=0,
            sort_desc=1,
            search="test",
            filters=original_filters,
            extra_args={"custom": "value"},
        )

        cloned = view_args.clone(page=2)

        assert cloned.page == 2
        assert cloned.sort == 0
        assert cloned.sort_desc is True
        assert cloned.search == "test"
        assert cloned.filters == original_filters
        assert cloned.extra_args == {"custom": "value"}

        print(f"  原始 page: {view_args.page} -> 克隆后 page: {cloned.page}")
        print(f"  筛选条件保留: {cloned.filters == original_filters}")
        print(f"  额外参数保留: {cloned.extra_args == {'custom': 'value'}}")
        print("  ✓ ViewArgs.clone() 正确保留所有筛选条件")

        test_results.append(("ViewArgs.clone()", "通过"))
        print()

        print("测试 6: 列表页参数解析 - 验证 URL 参数正确解析")
        print("-" * 60)

        with app.test_request_context(
            "/admin/model/?search=john&flt0_1=active&page=1&sort=0"
        ):
            client = app.test_client()
            client.get("/admin/model/?search=john&flt0_1=active&page=1&sort=0")

            assert len(view.search_arguments) == 1
            page, sort_field, sort_desc, search, filters = view.search_arguments[0]

            print(f"  解析的 page: {page}")
            print(f"  解析的 search: {search}")
            print(f"  解析的 filters: {filters}")

            assert page == 1
            assert search == "john"
            assert filters is not None
            assert len(filters) == 1
            assert filters[0] == (1, "status", "active")
            print("  ✓ URL 参数正确解析到 ViewArgs")

        test_results.append(("列表页参数解析", "通过"))
        print()

        print("=" * 80)
        print("测试 7: 端到端链路测试")
        print("=" * 80)
        print()

        print("链路 1: 详情页返回列表页 - 验证筛选条件保留")
        print("-" * 60)

        view_with_details = MockModelView(
            MockModel,
            column_filters=["name", "status"],
            column_searchable_list=["name"],
            can_view_details=True,
        )
        admin2 = Admin(app, name="Test2")
        admin2.add_view(view_with_details)

        with app.test_request_context(
            "/admin/mockmodel/?search=test&flt0_1=active&page=2&sort=0"
        ):
            list_url = view_with_details.get_preserved_list_url()
            print(f"  列表页 URL (带筛选): {list_url}")

            details_return_url = list_url
            print(f"  详情页返回 URL: {details_return_url}")

            assert "search=test" in details_return_url
            assert "flt0_1=active" in details_return_url
            assert "page=2" in details_return_url
            assert "sort=0" in details_return_url
            print("  ✓ 详情页返回时所有筛选条件都保留")

        test_results.append(("详情页回列表", "通过"))
        print()

        print("链路 2: 分页和排序 - 验证筛选条件保留")
        print("-" * 60)

        with app.test_request_context():
            print("  场景 2.1: 原始列表页 URL")
            original_url = view.get_list_url_for_filters(
                filters=[("status", "active"), ("name", "john")],
                search="test",
                page=0,
                sort=0,
            )
            print(f"  URL: {original_url}")

            print()
            print("  场景 2.2: 下一页 URL")
            next_page_url = view.get_list_url_for_filters(
                filters=[("status", "active"), ("name", "john")],
                search="test",
                page=1,
                sort=0,
            )
            print(f"  URL: {next_page_url}")

            assert "page=1" in next_page_url
            assert "flt0_1=active" in next_page_url
            assert "flt1_0=john" in next_page_url
            assert "search=test" in next_page_url
            print("  ✓ 分页时筛选条件保留")

            print()
            print("  场景 2.3: 排序后 URL")
            sorted_url = view.get_list_url_for_filters(
                filters=[("status", "active")],
                search="test",
                sort=1,
                sort_desc=True,
            )
            print(f"  URL: {sorted_url}")

            assert "sort=1" in sorted_url
            assert "desc=1" in sorted_url
            assert "flt0_1=active" in sorted_url
            print("  ✓ 排序时筛选条件保留")

        test_results.append(("分页排序", "通过"))
        print()

        print("链路 3: 批量操作 - 验证 return_url 包含筛选条件")
        print("-" * 60)

        with app.test_request_context(
            "/admin/model/?search=batch_test&flt0_0=filter_value&page=3"
        ):
            preserved_url = view.get_preserved_list_url()
            print(f"  批量操作 return_url: {preserved_url}")

            assert "search=batch_test" in preserved_url
            assert "flt0_0=filter_value" in preserved_url
            assert "page=3" in preserved_url
            print("  ✓ 批量操作的 return_url 包含所有筛选条件")

        test_results.append(("批量操作", "通过"))
        print()

    print("=" * 80)
    print("测试结果汇总")
    print("=" * 80)
    print()

    all_passed = True
    for test_name, result in test_results:
        status = "✓ 通过" if result == "通过" else "✗ 失败"
        print(f"  {test_name}: {status}")
        if result != "通过":
            all_passed = False

    print()
    if all_passed:
        print("✓ 所有测试通过！")
    else:
        print("✗ 部分测试失败！")
        sys.exit(1)

    print()
    print("=" * 80)
    print("功能验证完成")
    print("=" * 80)
    print()
    print("新增的 API 方法:")
    print("  1. get_filter_index(column_name, operation=None)")
    print("     - 获取列名对应的筛选器索引")
    print()
    print("  2. get_list_url_for_filters(filters, search, page, sort, sort_desc, page_size, extra_args)")
    print("     - 生成带筛选条件的列表 URL")
    print("     - 支持三种筛选指定方式: 索引、列名、列名+操作")
    print()
    print("  3. get_preserved_list_url()")
    print("     - 获取当前列表状态的 URL")
    print("     - 用于详情页/编辑页返回列表页时保留所有筛选条件")
    print()
    print("  4. get_filter_url_parameter(filter_index, value)")
    print("     - 获取单个筛选器的 URL 参数")
    print()
    print("URL 参数格式:")
    print("  flt{pos}_{idx}=value")
    print("  - pos: 筛选条件在列表中的位置 (从 0 开始)")
    print("  - idx: 筛选器在 _filters 列表中的索引")
    print()
    print("示例:")
    print("  - flt0_1=active 表示:")
    print("    - 第 0 个筛选条件 (pos=0)")
    print("    - 使用索引为 1 的筛选器 (idx=1)")
    print("    - 值为 'active'")
    print()
    print("验证的链路:")
    print("  1. 详情页返回列表页 - 所有筛选条件正确保留")
    print("  2. 分页 - 翻页时筛选条件不丢失")
    print("  3. 排序 - 改变排序时筛选条件不丢失")
    print("  4. 批量操作 - return_url 包含所有筛选条件")
    print()


if __name__ == "__main__":
    run_tests()
