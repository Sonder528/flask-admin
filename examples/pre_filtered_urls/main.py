"""
示例：预筛选 URL 生成和解析

运行方式：
    uv run python main.py

测试链路：
1. 详情页回列表 - 筛选条件保留
2. 翻页后条件不丢
3. 切排序后条件不丢
4. 批量操作后带着原条件回到列表
"""

from flask import Flask, redirect, url_for, request, jsonify
from flask_admin import Admin, expose
from flask_admin.contrib.sqla import ModelView
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
app.config["SECRET_KEY"] = "123456790"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["WTF_CSRF_ENABLED"] = False

db = SQLAlchemy(app)


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    email = db.Column(db.String(100))
    status = db.Column(db.String(20))
    age = db.Column(db.Integer)

    def __str__(self):
        return f"User(id={self.id}, name={self.name})"


class UserView(ModelView):
    column_list = ["id", "name", "email", "status", "age"]
    column_searchable_list = ["name", "email"]
    column_filters = ["name", "status", "age"]
    can_view_details = True
    can_delete = True
    can_edit = True
    page_size = 5

    column_editable_list = ["name", "status"]

    action_disallowed_list = []

    def _debug_view_args(self):
        view_args = self._get_list_extra_args()
        return {
            "page": view_args.page,
            "page_size": view_args.page_size,
            "sort": view_args.sort,
            "sort_desc": view_args.sort_desc,
            "search": view_args.search,
            "filters": view_args.filters,
            "extra_args": view_args.extra_args,
        }

    @expose("/debug-args/")
    def debug_args(self):
        return jsonify(self._debug_view_args())

    @expose("/test-preserved-url/")
    def test_preserved_url(self):
        preserved_url = self.get_preserved_list_url()
        return jsonify({
            "preserved_url": preserved_url,
            "current_args": self._debug_view_args(),
        })

    @expose("/test-generate-url/")
    def test_generate_url(self):
        url = self.get_list_url_for_filters(
            filters=[("status", "active")],
            search="john",
            page=1,
            sort=0,
            sort_desc=True,
        )
        return jsonify({
            "generated_url": url,
        })

    @expose("/view-related/<int:user_id>/")
    def view_related(self, user_id):
        user = db.session.get(User, user_id)
        if not user:
            return redirect(url_for(".index_view"))

        return redirect(
            self.get_list_url_for_filters(
                filters=[("status", user.status)],
                search=user.name.split()[0] if user.name else None,
            )
        )


admin = Admin(app, name="预筛选 URL 示例", template_mode="bootstrap4")
admin.add_view(UserView(User, db.session, name="用户管理"))


@app.route("/")
def index():
    return """
    <html>
        <head>
            <title>预筛选 URL 示例</title>
            <style>
                body { font-family: Arial, sans-serif; max-width: 800px; margin: 0 auto; padding: 20px; }
                .section { margin: 20px 0; padding: 20px; border: 1px solid #ddd; border-radius: 5px; }
                h2 { color: #333; }
                a { color: #0066cc; text-decoration: none; }
                a:hover { text-decoration: underline; }
                .test-link { display: block; margin: 10px 0; padding: 10px; background: #f5f5f5; border-radius: 4px; }
            </style>
        </head>
        <body>
            <h1>预筛选 URL 示例</h1>
            
            <div class="section">
                <h2>1. 访问管理后台</h2>
                <p>先访问管理后台查看用户列表：</p>
                <a href="/admin/user/" class="test-link">→ 用户管理页面</a>
            </div>

            <div class="section">
                <h2>2. 测试 API 端点</h2>
                
                <p><strong>测试 1: 生成预筛选 URL</strong></p>
                <a href="/admin/user/test-generate-url/" class="test-link">
                    → 生成带筛选条件的 URL (status=active, search=john)
                </a>
                
                <p><strong>测试 2: 保留当前 URL 状态</strong></p>
                <p>先访问带筛选条件的列表页，再点击此链接：</p>
                <a href="/admin/user/?search=john&flt0_1=active" class="test-link">
                    → 先访问: ?search=john&flt0_1=active (状态筛选)
                </a>
                <a href="/admin/user/test-preserved-url/" class="test-link">
                    → 然后点击查看保留的 URL
                </a>
            </div>

            <div class="section">
                <h2>3. 测试链路</h2>
                
                <h3>链路 1: 详情页回列表</h3>
                <p>步骤：</p>
                <ol>
                    <li>访问带筛选条件的列表页</li>
                    <li>点击某个用户的 "查看" 按钮进入详情页</li>
                    <li>点击详情页的 "返回" 按钮</li>
                    <li>验证筛选条件是否保留</li>
                </ol>
                <a href="/admin/user/?search=john&flt0_1=active" class="test-link">
                    → 开始测试: 访问带筛选条件的列表页
                </a>
                
                <h3>链路 2: 翻页后条件不丢</h3>
                <p>步骤：</p>
                <ol>
                    <li>访问带筛选条件的列表页</li>
                    <li>点击分页按钮翻页</li>
                    <li>验证筛选条件是否还在 URL 中</li>
                </ol>
                
                <h3>链路 3: 切排序后条件不丢</h3>
                <p>步骤：</p>
                <ol>
                    <li>访问带筛选条件的列表页</li>
                    <li>点击列标题改变排序</li>
                    <li>验证筛选条件是否还在 URL 中</li>
                </ol>
                
                <h3>链路 4: 批量操作后带着原条件回到列表</h3>
                <p>步骤：</p>
                <ol>
                    <li>访问带筛选条件的列表页</li>
                    <li>选择几条记录</li>
                    <li>执行批量操作（如删除）</li>
                    <li>验证返回后筛选条件是否保留</li>
                </ol>
            </div>

            <div class="section">
                <h2>4. 直接生成预筛选 URL</h2>
                <p>这些 URL 可以从其他页面或详情页生成：</p>
                
                <a href="/admin/user/?flt0_1=active" class="test-link">
                    → 只显示 active 状态的用户 (flt0_1=active)
                </a>
                
                <a href="/admin/user/?search=john" class="test-link">
                    → 搜索 "john" (search=john)
                </a>
                
                <a href="/admin/user/?flt0_1=active&search=john" class="test-link">
                    → active 状态 + 搜索 "john" (组合条件)
                </a>
                
                <a href="/admin/user/?flt0_1=active&page=1&sort=0&desc=1" class="test-link">
                    → active 状态 + 第2页 + 按 name 降序 (带分页排序)
                </a>
            </div>

            <div class="section">
                <h2>5. 从详情页跳转到相关用户</h2>
                <p>点击用户详情页中的链接，可以跳转到相同状态的用户列表：</p>
                <a href="/admin/user/view-related/1/" class="test-link">
                    → 查看与 ID=1 用户相同状态的其他用户
                </a>
            </div>
        </body>
    </html>
    """


def init_data():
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
    print("=" * 60)
    print("测试数据已初始化")
    print("=" * 60)
    print()
    print("用户列表:")
    for u in User.query.all():
        print(f"  ID: {u.id}, Name: {u.name}, Status: {u.status}, Age: {u.age}")
    print()


if __name__ == "__main__":
    with app.app_context():
        init_data()
    
    print("=" * 60)
    print("预筛选 URL 示例应用已启动")
    print("=" * 60)
    print()
    print("访问地址:")
    print("  - 首页: http://localhost:5000/")
    print("  - 管理后台: http://localhost:5000/admin/")
    print("  - 用户管理: http://localhost:5000/admin/user/")
    print()
    print("测试用 URL:")
    print("  - 带筛选: http://localhost:5000/admin/user/?flt0_1=active")
    print("  - 带搜索: http://localhost:5000/admin/user/?search=john")
    print("  - 组合条件: http://localhost:5000/admin/user/?flt0_1=active&search=john")
    print("  - 带分页排序: http://localhost:5000/admin/user/?flt0_1=active&page=1&sort=0&desc=1")
    print()
    print("按 Ctrl+C 停止服务器")
    print()
    
    app.run(debug=True, port=5000, use_reloader=False)
