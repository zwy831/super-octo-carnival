from flask import Blueprint, request, jsonify

from db_config import get_conn

report_bp = Blueprint("report", __name__)

@report_bp.route("/monthly", methods=["GET"])
def monthly_report():
    user_id = request.args.get("user_id", type=int)
    month = request.args.get("month")
    if not user_id or not month:
        return jsonify({"code":400, "msg":"缺少user_id或month"}),400

    conn = get_conn()
    cur = conn.cursor()
    # 当月总额、笔数
    cur.execute('''
        SELECT SUM(amount), COUNT(id)
        FROM consume
        WHERE user_id=? AND strftime('%Y-%m', consume_time)=?
    ''', (user_id, month))
    sum_row = cur.fetchone()
    sum_month = sum_row[0] if sum_row[0] else 0
    cnt_month = sum_row[1] if sum_row[1] else 0

    # 花钱最多类别
    cur.execute('''
        SELECT category, SUM(amount)
        FROM consume
        WHERE user_id=? AND strftime('%Y-%m', consume_time)=?
        GROUP BY category
        ORDER BY SUM(amount) DESC LIMIT 1
    ''', (user_id, month))
    top_cat = cur.fetchone()
    top_category = top_cat[0] if top_cat else "无"

    conn.close()

    # 简单消费性格画像，课程设计展示用
    if sum_month < 1000:
        portrait = "节俭型，消费克制"
    elif sum_month < 4000:
        portrait = "稳健型，消费比较均衡"
    else:
        portrait = "开放型，消费活跃度高"

    return jsonify({
        "code":200,
        "month": month,
        "total": sum_month,
        "count": cnt_month,
        "top_category": top_category,
        "portrait": portrait
    })

