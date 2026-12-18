from flask import Blueprint, request, jsonify
import hashlib
import os

from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired

from db_config import get_conn

auth_bp = Blueprint('auth', __name__)

# 记住我令牌的签名密钥。生产环境建议用环境变量 AUTH_SECRET 覆盖。
SECRET_KEY = os.getenv("AUTH_SECRET", "consume_warn_dev_secret_change_me")
TOKEN_MAX_AGE = 24 * 3600  # 令牌有效期：1 天
_serializer = URLSafeTimedSerializer(SECRET_KEY, salt="consume-auth-token")


def hash_pwd(pwd):
    """密码加盐哈希，数据库里不存明文"""
    return hashlib.sha256(("consume_warn_salt_" + pwd).encode("utf-8")).hexdigest()


def make_token(user_id):
    """签发带时间戳的签名令牌"""
    return _serializer.dumps({"uid": user_id})


def parse_token(token):
    """校验令牌，成功返回 user_id，过期/伪造返回 None"""
    if not token:
        return None
    try:
        data = _serializer.loads(token, max_age=TOKEN_MAX_AGE)
        return data.get("uid")
    except (BadSignature, SignatureExpired):
        return None


# 注册接口
@auth_bp.route('/register', methods=['POST'])
def register():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""
    if not username or not password:
        return jsonify({"code":400, "msg":"用户名和密码不能为空"}), 400

    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute("INSERT INTO user(username, password) VALUES (?, ?)",
                    (username, hash_pwd(password)))
        conn.commit()
        return jsonify({"code":200, "msg":"注册成功"})
    except Exception:
        return jsonify({"code":400, "msg":"用户名已存在"}),400
    finally:
        conn.close()


# 登录接口
@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""
    if not username or not password:
        return jsonify({"code":400, "msg":"用户名和密码不能为空"}),400

    conn = get_conn()
    cur = conn.cursor()
    # 同时兼容两种：新用户是哈希，早期测试留下的明文也能登录
    cur.execute(
        "SELECT id FROM user WHERE username=? AND (password=? OR password=?)",
        (username, hash_pwd(password), password)
    )
    row = cur.fetchone()
    conn.close()
    if row:
        result = {"code":200, "msg":"登录成功", "user_id": row[0]}
        # 勾选“一天内免登录”时，签发 24 小时有效的令牌
        if data.get("remember"):
            result["token"] = make_token(row[0])
        return jsonify(result)
    else:
        return jsonify({"code":401, "msg":"账号或密码错误"}),401


# 记住我：刷新页面后用令牌换回登录状态
@auth_bp.route('/verify', methods=['GET'])
def verify_token():
    token = request.args.get("token", "")
    user_id = parse_token(token)
    if not user_id:
        return jsonify({"code":401, "msg":"登录已过期或令牌无效"}), 401

    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT id, username FROM user WHERE id=?", (user_id,))
    row = cur.fetchone()
    conn.close()

    if not row:
        return jsonify({"code":401, "msg":"用户不存在"}), 401
    return jsonify({"code":200, "user_id": row[0], "username": row[1]})
