from flask import Blueprint, request, jsonify

from db_config import get_conn

analysis_bp = Blueprint("analysis", __name__)

# 1. 类别统计（饼图）
@analysis_bp.route("/category", methods=["GET"])
def category_stat():
    user_id = request.args.get("user_id", type=int)
    if not user_id:
        return jsonify({"code":400, "msg":"缺少user_id"}),400
    conn = get_conn()
    cur = conn.cursor()
    cur.execute('''
        SELECT category, SUM(amount)
        FROM consume
        WHERE user_id = ?
        GROUP BY category
    ''', (user_id,))
    rows = cur.fetchall()
    conn.close()
    res = [{"category":r[0], "amount":r[1]} for r in rows]
    return jsonify({"code":200, "data":res})

# 2. 平台统计（柱状图）
@analysis_bp.route("/platform", methods=["GET"])
def platform_stat():
    user_id = request.args.get("user_id", type=int)
    if not user_id:
        return jsonify({"code":400, "msg":"缺少user_id"}),400
    conn = get_conn()
    cur = conn.cursor()
    cur.execute('''
        SELECT platform, SUM(amount)
        FROM consume
        WHERE user_id = ?
        GROUP BY platform
    ''', (user_id,))
    rows = cur.fetchall()
    conn.close()
    res = [{"platform":r[0], "amount":r[1]} for r in rows]
    return jsonify({"code":200, "data":res})

# 3. 按日期消费折线图
@analysis_bp.route("/date", methods=["GET"])
def date_stat():
    user_id = request.args.get("user_id", type=int)
    if not user_id:
        return jsonify({"code":400, "msg":"缺少user_id"}),400
    conn = get_conn()
    cur = conn.cursor()
    cur.execute('''
        SELECT DATE(consume_time), SUM(amount)
        FROM consume
        WHERE user_id = ?
        GROUP BY DATE(consume_time)
        ORDER BY DATE(consume_time)
    ''', (user_id,))
    rows = cur.fetchall()
    conn.close()
    res = [{"date":r[0], "amount":r[1]} for r in rows]
    return jsonify({"code":200, "data":res})

# 4. 小额高频消费统计
@analysis_bp.route("/small_freq", methods=["GET"])
def small_freq_stat():
    user_id = request.args.get("user_id", type=int)
    threshold = request.args.get("threshold", 50, type=float)
    if not user_id:
        return jsonify({"code":400, "msg":"缺少user_id"}),400
    conn = get_conn()
    cur = conn.cursor()
    cur.execute('''
        SELECT id, amount, category, consume_time
        FROM consume
        WHERE user_id = ? AND amount < ?
        ORDER BY consume_time
    ''', (user_id, threshold))
    rows = cur.fetchall()
    conn.close()
    res = [{"id":r[0],"amount":r[1],"category":r[2],"time":r[3]} for r in rows]
    return jsonify({"code":200, "count":len(res), "list":res})

