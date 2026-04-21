"""
示例：预筛选 URL 生成和解析

这个示例展示了如何使用 Flask-Admin 新增的 API 来：
1. 从详情页或自定义入口生成带筛选条件的列表页链接
2. 确保列表状态正确还原
3. 确保分页、排序、批量操作不会丢失筛选条件

运行方式：
    python main.py
"""

from flask import Flask, redirect, url_for
from flask_admin import Admin, expose
from flask_admin.contrib.sqla import ModelView
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
app.config["SECRET_KEY"] = "123456790"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    email = db.Column(db.String(100))
    status = db.Column(db.String(20))
    age = db.Column(db.Integer)

    def __str__(self):
        return f"User(id={self.id}, name={self.name})"


class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    category = db.Column(db.String(50))
    price = db.Column(db.Float)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    user = db.relationship("User", backref="products")


class UserView(ModelView):
    column_list = ["id", "name", "email", "status", "age"]
    column_searchable_list = ["name", "email"]
    column_filters = ["name", "status", "age"]
    can_view_details = True
    can_export = True

    @expose("/view-related-products/<int:user_id>/")
    def view_related_products(self, user_id):
        user = db.session.get(User, user_id)
        if not user:
            return redirect(url_for(".index_view"))

        product_view = self.admin._views[1]

        url = product_view.get_list_url_for_filters(
            filters=[("user", user.id)],
            search=user.name,
        )

        return redirect(url)

    def get_save_return_url(self, model, is_created):
        if is_created:
            return self.get_list_url_for_filters(
                filters=[("status", model.status)],
                search=model.name,
            )
        return super().get_save_return_url(model, is_created)


class ProductView(ModelView):
    column_list = ["id", "name", "category", "price", "user"]
    column_searchable_list = ["name", "category"]
    column_filters = ["name", "category", "price", "user"]
    can_view_details = True

    def get_save_return_url(self, model, is_created):
        return self.get_list_url_for_filters(
            filters=[("category", model.category)],
            search=model.name,
            sort=3,
            sort_desc=True,
        )


class DashboardView(ModelView):
    can_create = False
    can_edit = False
    can_delete = False
    can_view_details = False

    @expose("/")
    def index(self):
        user_view = self.admin._views[0]
        product_view = self.admin._views[1]

        active_users_url = user_view.get_list_url_for_filters(
            filters=[("status", "active")],
            search="john",
        )

        premium_products_url = product_view.get_list_url_for_filters(
            filters=[("category", "premium")],
            page_size=50,
        )

        return self.render(
            "dashboard.html",
            active_users_url=active_users_url,
            premium_products_url=premium_products_url,
        )


admin = Admin(app, name="示例：预筛选 URL", template_mode="bootstrap4")
admin.add_view(UserView(User, db.session, name="用户管理"))
admin.add_view(ProductView(Product, db.session, name="产品管理"))


@app.route("/")
def index():
    with app.test_request_context():
        user_view = admin._views[0]
        product_view = admin._views[1]

        print("=" * 80)
        print("示例 1: 使用列名生成筛选 URL")
        print("=" * 80)
        url1 = user_view.get_list_url_for_filters(
            filters=[("status", "active")],
            search="john",
        )
        print(f"URL: {url1}")
        print()

        print("=" * 80)
        print("示例 2: 使用多个筛选条件")
        print("=" * 80)
        url2 = user_view.get_list_url_for_filters(
            filters=[("status", "active"), ("age", "30")],
            search="test",
            page=1,
            sort=0,
            sort_desc=True,
        )
        print(f"URL: {url2}")
        print()

        print("=" * 80)
        print("示例 3: 使用筛选器索引")
        print("=" * 80)
        url3 = user_view.get_list_url_for_filters(
            filters=[(0, "john"), (1, "active")],
        )
        print(f"URL: {url3}")
        print()

        print("=" * 80)
        print("示例 4: 获取筛选器索引")
        print("=" * 80)
        idx = user_view.get_filter_index("name")
        print(f"'name' 列的筛选器索引: {idx}")

        idx2 = user_view.get_filter_index("status")
        print(f"'status' 列的筛选器索引: {idx2}")
        print()

        print("=" * 80)
        print("示例 5: 获取当前列表状态的 URL (get_preserved_list_url)")
        print("=" * 80)
        print("注意: 这个方法需要在请求上下文中使用，用于从详情页返回列表页时保留状态")
        print()

        print("=" * 80)
        print("示例 6: 获取筛选器的 URL 参数")
        print("=" * 80)
        params = user_view.get_filter_url_parameter(0, "test_value")
        print(f"筛选器 0 的 URL 参数: {params}")
        print()

    return """
    <html>
        <head><title>预筛选 URL 示例</title></head>
        <body>
            <h1>预筛选 URL 示例</h1>
            <p>请查看控制台输出了解详细示例。</p>
            <p><a href="/admin/">访问管理后台</a></p>
            <h2>功能说明</h2>
            <ul>
                <li><strong>get_list_url_for_filters()</strong> - 生成带筛选条件的列表 URL</li>
                <li><strong>get_filter_index()</strong> - 获取列名对应的筛选器索引</li>
                <li><strong>get_preserved_list_url()</strong> - 获取当前列表状态的 URL</li>
                <li><strong>get_filter_url_parameter()</strong> - 获取单个筛选器的 URL 参数</li>
            </ul>
            <h2>使用场景</h2>
            <ol>
                <li>从详情页点击链接跳转到预筛选的列表页</li>
                <li>保存记录后重定向到相关记录的列表页</li>
                <li>从仪表盘或自定义页面快速跳转到预筛选的列表</li>
            </ol>
            <h2>确保筛选条件不丢失</h2>
            <p>现有的分页、排序、批量操作都已正确使用 view_args.clone() 来保留筛选条件：</p>
            <ul>
                <li>分页: pager_url 使用 view_args.clone(page=p)</li>
                <li>排序: sort_url 使用 view_args.clone(sort=column, sort_desc=desc)</li>
                <li>页面大小: page_size_url 使用 view_args.clone(page_size=s)</li>
                <li>批量操作: return_url 由 self._get_list_url(view_args) 生成</li>
            </ul>
        </body>
    </html>
    """


def init_data():
    db.create_all()

    users = [
        User(name="John Doe", email="john@example.com", status="active", age=30),
        User(name="Jane Smith", email="jane@example.com", status="active", age=25),
        User(name="Bob Wilson", email="bob@example.com", status="inactive", age=35),
        User(name="Alice Brown", email="alice@example.com", status="active", age=28),
    ]
    for u in users:
        db.session.add(u)

    products = [
        Product(name="Laptop Pro", category="premium", price=1299.99, user_id=1),
        Product(name="Mouse Basic", category="basic", price=29.99, user_id=1),
        Product(name="Keyboard Pro", category="premium", price=99.99, user_id=2),
        Product(name="Monitor 4K", category="premium", price=599.99, user_id=3),
    ]
    for p in products:
        db.session.add(p)

    db.session.commit()
    print("测试数据已初始化")


if __name__ == "__main__":
    with app.app_context():
        init_data()
    app.run(debug=True, port=5000)
