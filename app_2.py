from flask import Flask, jsonify
from flask_cors import CORS

from auth import auth_bp
from consume_api import consume_bp
from analysis import analysis_bp
from warning import warning_bp
from report import report_bp

app = Flask(__name__)
CORS(app)

app.register_blueprint(auth_bp, url_prefix="/api/auth")
app.register_blueprint(consume_bp, url_prefix="/api/consume")
app.register_blueprint(analysis_bp, url_prefix="/api/analysis")
app.register_blueprint(warning_bp, url_prefix="/api/warning")
app.register_blueprint(report_bp, url_prefix="/api/report")


# 根路径返回接口清单，浏览器打开 http://127.0.0.1:5000 就能看到全部接口，方便测试
@app.route("/", methods=["GET"])
def index():
    return jsonify({
        "code": 200,
        "msg": "消费预警系统后端已启动",
        "api": {
            "认证": {
                "注册": "POST /api/auth/register  {username, password}",
                "登录": "POST /api/auth/login  {username, password}"
            },
            "账目": {
                "新增": "POST /api/consume/add",
                "列表": "GET /api/consume/list?user_id=1",
                "修改": "PUT /api/consume/update/<id>",
                "删除": "DELETE /api/consume/delete/<id>",
                "汇总": "GET /api/consume/summary?user_id=1"
            },
            "分析": {
                "类别统计": "GET /api/analysis/category?user_id=1",
                "平台统计": "GET /api/analysis/platform?user_id=1",
                "按日统计": "GET /api/analysis/date?user_id=1",
                "小额高频": "GET /api/analysis/small_freq?user_id=1&threshold=50"
            },
            "预警": {
                "三维风险": "GET /api/warning/risk?user_id=1&month=2026-12",
                "月末预测": "GET /api/warning/predict?user_id=1&month=2026-12&budget=5000"
            },
            "报告": {
                "月度报告": "GET /api/report/monthly?user_id=1&month=2026-12"
            }
        }
    })


if __name__ == '__main__':
    app.run(debug=True)
