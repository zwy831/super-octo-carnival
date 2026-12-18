from flask import Blueprint, request, jsonify
import calendar

from db_config import get_conn

warning_bp = Blueprint("warning", __name__)

# 三维风险计算、大额预警、冲动消费明细
@warning_bp.route("/risk", methods=["GET"])
def risk_calc():
    user_id = request.args.get("user_id", type=int)
    month = request.args.get("month")  # 格式 2026-12
    big_threshold = request.args.get("big_threshold", 500, type=float)
    if not user_id or not month:
        return jsonify({"code":400, "msg":"缺少user_id或month"}),400

    conn = get_conn()
    cur = conn.cursor()
    # 当月全部账单
    cur.execute('''
        SELECT id, amount, category, consume_time, mood, remark
        FROM consume
        WHERE user_id=? AND strftime('%Y-%m', consume_time)=?
        ORDER BY consume_time
    ''', (user_id, month))
    bills = cur.fetchall()
    conn.close()

    bill_list = []
    big_count = 0
    impulse_list = []
    total_month = 0
    for b in bills:
        item = {
            "id":b[0], "amount":b[1], "category":b[2],
            "consume_time":b[3], "mood":b[4], "remark":b[5]
        }
        total_month += b[1]
        if b[1] >= big_threshold:
            big_count += 1
            impulse_list.append(item)
        bill_list.append(item)

    # 简单风险等级（课程设计够用，后面你们可以自己调公式）
    if big_count >= 3 or total_month > 8000:
        level = "高风险"
    elif big_count >= 1 or total_month > 4000:
        level = "中风险"
    else:
        level = "低风险"

    return jsonify({
        "code":200,
        "level": level,
        "month_total": total_month,
        "big_consume_count": big_count,
        "impulse_detail": impulse_list
    })

# 月末花销预测
@warning_bp.route("/predict", methods=["GET"])
def predict_budget():
    user_id = request.args.get("user_id", type=int)
    month = request.args.get("month")
    budget = request.args.get("budget", 5000, type=float)
    if not user_id or not month:
        return jsonify({"code":400, "msg":"缺少user_id或month"}),400

    conn = get_conn()
    cur = conn.cursor()

    # 当月总花销、总笔数
    cur.execute('''
        SELECT SUM(amount), COUNT(id)
        FROM consume
        WHERE user_id=? AND strftime('%Y-%m', consume_time)=?
    ''', (user_id, month))
    row = cur.fetchone()
    sum_now = row[0] if row[0] else 0
    cnt_now = row[1] if row[1] else 0

    # 当月最后一天有记账的日期（用来推算日均）
    # 注意：这里必须单独查，不能和 SUM() 混在一条 SQL 里，
    # 否则 SQLite 会随机取某一行的日期，算出来的预测值是错的
    cur.execute('''
        SELECT MAX(strftime('%d', consume_time))
        FROM consume
        WHERE user_id=? AND strftime('%Y-%m', consume_time)=?
    ''', (user_id, month))
    d = cur.fetchone()[0]
    conn.close()

    day_now = int(d) if d else 0

    # 当月实际天数（2 月 28/29 天、31 天的月份都要对）
    try:
        year, mon = map(int, month.split("-"))
        day_total = calendar.monthrange(year, mon)[1]
    except Exception:
        day_total = 30

    if day_now <= 0:
        predict = sum_now
    else:
        predict = sum_now / day_now * day_total

    over = predict > budget
    return jsonify({
        "code":200,
        "spent": sum_now,
        "count": cnt_now,
        "day_now": day_now,
        "day_total": day_total,
        "predict_total": round(predict,2),
        "budget": budget,
        "is_over": over
    })
