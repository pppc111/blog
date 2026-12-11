# 折页笔记 · Django 个人博客

「折页笔记」是一个采用浅暖黄配色的 Django 个人博客。首页介绍站主 pppc，并按创建时间从新到旧列出文章，显示标题、日期、摘要和署名。游客可以阅读全文。文章行右侧的箭头下显示发布者的用户名，登录后自己的文章显示为「我」。登录用户可以发文，前台编辑权限归文章作者。

## 在 Windows 启动

双击本目录的 `启动博客.cmd`，保持弹出的终端窗口打开，再访问 <http://127.0.0.1:8010/>。脚本检查 Python 和依赖，并应用数据库迁移。第一次运行可能需要下载 Python 依赖。

也可以在本目录的 PowerShell 逐行运行以下命令。需要 Python 3.12 至 3.14。

```powershell
python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
& .\.venv\Scripts\python.exe manage.py migrate
& .\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8010
```

终端显示 `Starting development server` 后即可打开首页。按 `Ctrl+C` 可停止服务器。若 8010 已被占用，可先打开该地址判断是否已经启动，或在手动启动命令和浏览器地址中同时改用 8011。

## 创建自己的用户和文章

普通用户可以从首页右上角打开「注册」，填写用户名、邮箱、密码与确认密码。注册成功后使用用户名和密码登录。课程指定的后台录入由超级用户完成。

1. 如需更换站主资料，在 `Blog/settings.py` 设置 `BLOG_AUTHOR` 和 `BLOG_BIO`。当前默认展示名是 `pppc`。简介中用 `\n` 分行，独立的一行「欢迎访问」会使用与问候语相同的标题样式。
2. 保持服务器运行，在同目录另开 PowerShell，执行下面的命令。密码输入时终端不会显示字符。

   ```powershell
   & .\.venv\Scripts\python.exe manage.py createsuperuser
   ```

3. 打开 <http://127.0.0.1:8010/admin/>，用刚创建的超级用户登录。在「文章」中添加两篇自己的短文，每篇选择对应的作者；创建时间自动生成。
4. 通过前台「注册」创建第二个普通账号。用作者账号从「写文章」发布一篇，再从「编辑文章」修改标题并保存。确认详情页的文章编号保持一致。
5. 用未登录的窗口访问首页，确认每篇文章显示日期和发布者用户名，点击标题可阅读全文。用作者账号回到首页，确认自己的文章标为「我」，其他文章仍显示对应的发布者用户名。
6. 用第二个账号直接打开作者文章的编辑地址，确认显示「无权编辑」和 HTTP 403。用不同浏览器或无痕窗口区分登录身份。
7. 重启后确认文章和作者仍能读取。为实验报告保留公开首页、作者编辑成功和其他账号被拒绝的网页截图。

## 文件与验证

| 文件 | 职责 |
|---|---|
| `Blog/settings.py`、`Blog/urls.py` | 首页站主资料、注册、登录和后台路由 |
| `blogs/models.py`、`blogs/migrations/` | `BlogPost` 的标题、正文、创建时间和作者 |
| `blogs/views.py`、`blogs/forms.py` | 公开读取、表单验证、发布归属与编辑授权 |
| `blogs/templates/blogs/index.html` | 首页简介、文章列表和署名规则 |
| `blogs/static/blogs/css/site.css` | 响应式布局和浅暖黄配色 |
| `requirements.txt`、`requirements-lock.txt` | 依赖范围和实测固定版本 |

```powershell
& .\.venv\Scripts\python.exe manage.py check
& .\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
& .\.venv\Scripts\python.exe run_tests.py
```

测试使用独立数据库，结果写入 `test-results.json`。本机文章与用户保存在 `db.sqlite3`。向 GitHub 上传时以「网站源码」为仓库根目录，提交源码、迁移、依赖和 README，跳过已被 `.gitignore` 排除的数据库、虚拟环境和缓存。

首页钢笔照片来自 [Unsplash](https://images.unsplash.com/photo-1455390582262-044cdead277a)，按 [Unsplash License](https://unsplash.com/license) 使用。
