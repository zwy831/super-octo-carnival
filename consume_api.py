from flask import Blueprint, request, jsonify

from db_config import get_conn

consume_bp = Blueprint("consume", __name__)

# 新增消费记录
@consume_bp.route("/add", methods=["POST"])
def add_consume():
    data = request.get_json()
    user_id = data.get("user_id")
    amount = data.get("amount")
    category = data.get("category")
    platform = data.get("platform")
    consume_time = data.get("consume_time")
    mood = data.get("mood")
    remark = data.get("remark", "")

    if not all([user_id, amount, category, platform, consume_time, mood]):
        return jsonify({"code":400, "msg":"参数不全"}), 400

    conn = get_conn()
    cur = conn.cursor()
    cur.execute('''
    INSERT INTO consume (user_id, amount, category, platform, consume_time, mood, remark)
    VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (user_id, amount, category, platform, consume_time, mood, remark))
    conn.commit()
    new_id = cur.lastrowid
    conn.close()
    return jsonify({"code":200, "msg":"添加成功", "id": new_id})

# 查询单用户全部账单（历史明细）
@consume_bp.route("/list", methods=["GET"])
def list_consume():
    user_id = request.args.get("user_id", type=int)
    if not user_id:
        return jsonify({"code":400, "msg":"缺少user_id"}),400
    conn = get_conn()
    cur = conn.cursor()
    cur.execute('''
    SELECT id, amount, category, platform, consume_time, mood, remark
    FROM consume WHERE user_id = ?
    ORDER BY consume_time DESC
    ''', (user_id,))
    rows = cur.fetchall()
    conn.close()
    res = []
    for r in rows:
        res.append({
            "id":r[0],
            "amount":r[1],
            "category":r[2],
            "platform":r[3],
            "consume_time":r[4],
            "mood":r[5],
            "remark":r[6]
        })
    return jsonify({"code":200, "data":res})

# 修改账单
@consume_bp.route("/update/<int:cid>", methods=["PUT"])
def update_consume(cid):
    data = request.get_json()
    amount = data.get("amount")
    category = data.get("category")
    platform = data.get("platform")
    consume_time = data.get("consume_time")
    mood = data.get("mood")
    remark = data.get("remark", "")

    conn = get_conn()
    cur = conn.cursor()
    cur.execute('''
    UPDATE consume
    SET amount=?, category=?, platform=?, consume_time=?, mood=?, remark=?
    WHERE id=?
    ''', (amount, category, platform, consume_time, mood, remark, cid))
    conn.commit()
    conn.close()
    return jsonify({"code":200, "msg":"修改成功"})

# 删除账单
@consume_bp.route("/delete/<int:cid>", methods=["DELETE"])
def delete_consume(cid):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("DELETE FROM consume WHERE id=?", (cid,))
    conn.commit()
    conn.close()
    return jsonify({"code":200, "msg":"删除成功"})

# 侧边栏统计：总支出、总笔数
@consume_bp.route("/summary", methods=["GET"])
def summary():
    user_id = request.args.get("user_id", type=int)
    if not user_id:
        return jsonify({"code":400, "msg":"缺少user_id"}),400
    conn = get_conn()
    cur = conn.cursor()
    cur.execute('''
    SELECT SUM(amount), COUNT(id) FROM consume WHERE user_id = ?
    ''', (user_id,))
    row = cur.fetchone()
    conn.close()
    total_amount = row[0] if row[0] else 0
    total_count = row[1] if row[1] else 0
    return jsonify({"code":200, "total_amount": total_amount, "total_count": total_count})

