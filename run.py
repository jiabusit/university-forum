import os
from app import create_app

# 默认使用生产配置
config_name = os.environ.get('FLASK_CONFIG', 'production')
app = create_app(config_name)

if __name__ == '__main__':
    # 生产环境应该使用 gunicorn/uwsgi，不要直接运行
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
