# -*- coding: utf-8 -*-
"""
消费预警系统 —— 联网版前端（Streamlit）

和旧版 app.py 的区别：
- 旧版：数据存在本地 records.json，单机使用。
- 本版：所有数据通过 Flask 后端接口读写，存进 SQLite 数据库。

启动方式（在项目根目录，先启动后端）：
    终端 1：python buget_warn\\app_2.py
    终端 2：python -m streamlit run app_api.py

如果后端不在本机，可设置环境变量 CONSUME_API_BASE，例如：
    set CONSUME_API_BASE=http://192.168.1.10:5000
"""

import os
from datetime import datetime, date

import pandas as pd
import plotly.express as px
import requests
import streamlit as st

# ----------------------------------------------------------------------
# 基础配置
# ----------------------------------------------------------------------
API_BASE = os.getenv("CONSUME_API_BASE", "http://127.0.0.1:5000").rstrip("/")

CATEGORIES = ["餐饮", "交通", "购物", "学习", "娱乐", "社交", "医疗", "其他"]
PLATFORMS = ["微信", "支付宝", "银行卡", "抖音直播", "淘宝", "京东", "其他"]
MOODS = ["开心", "平静", "焦虑", "后悔", "冲动"]

st.set_page_config(page_title="大学生消费预警系统（联网版）", page_icon="💰", layout="wide")

# 紫色主题（和旧版保持一致）
st.markdown(
    """
    <style>
        .stApp { background: linear-gradient(135deg, #f5f0ff 0%, #ffffff 100%); }
        h1, h2, h3 { color: #5b21b6; }
        .stButton>button {
            background-color: #7c3aed; color: white; border-radius: 8px;
        }
        .stButton>button:hover { background-color: #6d28d9; color: white; }

        /* 左侧竖排功能导航：窄卡片样式 */
        section[data-testid="stSidebar"] [data-testid="stRadio"] {
            width: 100%;
        }
        section[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] {
            display: flex;
            flex-direction: column;
            gap: 10px;
            width: 100%;
        }
        section[data-testid="stSidebar"] [data-testid="stRadio"] [data-testid="stRadioOption"] {
            display: flex;
            align-items: center;
            justify-content: flex-start;
            gap: 10px;
            width: 100%;
            margin: 0;
            box-sizing: border-box;
            padding: 11px 14px;
            border-radius: 14px;
            border: 1px solid #e4d7ff;
            background: #ffffff;
            color: #4c1d95;
            font-size: 15px;
            font-weight: 600;
            cursor: pointer;
            transition: all .18s ease;
        }
        section[data-testid="stSidebar"] [data-testid="stRadio"] [data-testid="stRadioOption"]:hover {
            background: #f3ecff;
            border-color: #c4b5fd;
            transform: translateX(2px);
        }
        section[data-testid="stSidebar"] [data-testid="stRadio"] [data-testid="stRadioOption"]:has(input:checked) {
            background: linear-gradient(135deg, #7c3aed 0%, #8b5cf6 100%);
            border-color: #7c3aed;
            color: #ffffff;
            box-shadow: 0 8px 18px rgba(124, 58, 237, .28);
        }
        /* 隐藏默认小圆点，卡片底色已经能表示选中 */
        section[data-testid="stSidebar"] [data-testid="stRadio"] [data-testid="stRadioOption"] > div:first-child,
        section[data-testid="stSidebar"] [data-testid="stRadio"] [data-testid="stRadioIcon"],
        section[data-testid="stSidebar"] [data-testid="stRadio"] input[type="radio"] {
            display: none !important;
        }
        .nav-section-title {
            font-size: 13px;
            font-weight: 700;
            color: #6d28d9;
            margin: 14px 0 6px 2px;
        }

        /* 本月预算余额大卡片 */
        .budget-card {
            height: 100%;
            min-height: 138px;
            box-sizing: border-box;
            padding: 20px 24px;
            border-radius: 18px;
            border: 1px solid #e4d7ff;
            background: #ffffff;
            display: flex;
            flex-direction: column;
            justify-content: center;
            box-shadow: 0 8px 22px rgba(124, 58, 237, .10);
        }
        .budget-label {
            font-size: 15px;
            font-weight: 700;
            color: #6d28d9;
            margin-bottom: 8px;
        }
        .budget-value {
            font-size: clamp(30px, 3vw, 42px);
            font-weight: 800;
            line-height: 1.15;
            color: #dc2626;
            letter-spacing: -0.8px;
            white-space: nowrap;
        }
        .budget-sub {
            font-size: 13px;
            color: #6b7280;
            margin-top: 8px;
        }
        .budget-progress {
            height: 10px;
            border-radius: 999px;
            background: #ede9fe;
            overflow: hidden;
            margin-top: 14px;
        }
        .budget-progress-bar {
            height: 100%;
            border-radius: 999px;
            transition: width .3s ease;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


# ----------------------------------------------------------------------
# 接口封装
# ----------------------------------------------------------------------
# ----------------------------------------------------------------------
# 本地兜底：没有独立 Flask 服务时，在同一个进程里直接调用接口
# （Streamlit Cloud 这类只跑一个 Streamlit 应用的环境靠它工作）
# ----------------------------------------------------------------------
_LOCAL_APP = None


def _get_local_app():
    global _LOCAL_APP
    if _LOCAL_APP is None:
        import sys

        base_dir = os.path.dirname(os.path.abspath(__file__))
        backend_dir = os.path.join(base_dir, "buget_warn")
        # 本地是 buget_warn 子目录；云端仓库里后端模块可能直接放在根目录
        if not os.path.exists(os.path.join(backend_dir, "app_2.py")):
            backend_dir = base_dir
        if backend_dir not in sys.path:
            sys.path.insert(0, backend_dir)

        from app_2 import app as flask_app  # noqa: E402
        from init_db import init_database  # noqa: E402

        # 云端仓库一般不上传 *.db，这里自动建表，避免出现 no such table: user
        init_database()

        _LOCAL_APP = flask_app
    return _LOCAL_APP


def _local_request(method, path, params=None, json=None):
    """用 Flask 自带的测试客户端调用接口，不需要真的开 5000 端口。"""
    from urllib.parse import urlencode

    app = _get_local_app()
    query = ("?" + urlencode(params)) if params else ""
    with app.test_client() as client:
        resp = client.open(path + query, method=method, json=json)
        return resp.status_code, resp.get_json()


def api_request(method, path, **kwargs):
    """统一请求：连接失败给中文提示，业务 code 非 200 抛异常。"""
    status_code = None
    data = None

    try:
        resp = requests.request(method, API_BASE + path, timeout=8, **kwargs)
        status_code = resp.status_code
        data = resp.json()
    except requests.exceptions.Timeout:
        raise RuntimeError("请求超时，请检查后端是否卡住。")
    except Exception:
        # 连不上远端/本机 Flask（例如部署在 Streamlit Cloud），改用进程内调用
        try:
            status_code, data = _local_request(
                method,
                path,
                params=kwargs.get("params"),
                json=kwargs.get("json"),
            )
        except Exception as exc:
            raise RuntimeError(
                "连不上后端服务，进程内调用也失败了：\n\n"
                f"{exc}\n\n"
                "本地调试时请先在项目根目录运行 `python buget_warn\\app_2.py`，"
                "看到 `Running on http://127.0.0.1:5000` 后再刷新本页面。"
            )

    if not isinstance(data, dict):
        raise RuntimeError(f"后端返回的不是 JSON（HTTP {status_code}），请检查后端是否正常。")

    if data.get("code") != 200:
        raise RuntimeError(data.get("msg", f"请求失败（HTTP {status_code}）"))
    return data


def api_get(path, params=None):
    return api_request("GET", path, params=params)


def api_post(path, payload):
    return api_request("POST", path, json=payload)


def api_put(path, payload):
    return api_request("PUT", path, json=payload)


def api_delete(path):
    return api_request("DELETE", path)


def clear_token():
    """从网址参数里删除记住我的令牌（兼容不同 Streamlit 版本）"""
    if "token" in st.query_params:
        del st.query_params["token"]


def get_records():
    """拉取当前用户全部账单，并解析出日期、小时、月份等方便统计的字段。"""
    user_id = st.session_state["user_id"]
    data = api_get("/api/consume/list", {"user_id": user_id})
    df = pd.DataFrame(data.get("data", []))
    if df.empty:
        return df
    df["dt"] = pd.to_datetime(df["consume_time"], errors="coerce")
    df["date"] = df["dt"].dt.date
    df["hour"] = df["dt"].dt.hour
    df["month"] = df["dt"].dt.strftime("%Y-%m")
    return df


def month_picker():
    """统一的月份选择器，返回 'YYYY-MM'。"""
    picked = st.date_input("选择月份", value=date.today(), key="month_picker")
    return picked.strftime("%Y-%m")


# ----------------------------------------------------------------------
# 登录 / 注册
# ----------------------------------------------------------------------
def login_view():
    st.title("💰 大学生消费预警系统")
    st.caption("联网版 · 数据保存在后端数据库，需要先登录")

    tab_login, tab_register = st.tabs(["登录", "注册"])

    with tab_login:
        username = st.text_input("用户名", key="login_user")
        password = st.text_input("密码", type="password", key="login_pwd")
        remember = st.checkbox("一天内免登录（记住我）", key="remember_me")
        if st.button("登录", type="primary"):
            if not username or not password:
                st.warning("请输入用户名和密码")
                return
            try:
                res = api_post("/api/auth/login", {
                    "username": username.strip(),
                    "password": password,
                    "remember": remember,
                })
                st.session_state["user_id"] = res["user_id"]
                st.session_state["username"] = username.strip()
                # 勾选记住我：把签名令牌放进网址，刷新后可自动恢复登录
                if remember and res.get("token"):
                    st.query_params["token"] = res["token"]
                else:
                    clear_token()
                st.success("登录成功！")
                st.rerun()
            except RuntimeError as e:
                st.error(str(e))

    with tab_register:
        new_user = st.text_input("用户名", key="reg_user")
        new_pwd = st.text_input("密码", type="password", key="reg_pwd")
        confirm_pwd = st.text_input("确认密码", type="password", key="reg_pwd2")
        if st.button("注册", type="primary"):
            if not new_user or not new_pwd:
                st.warning("用户名和密码不能为空")
            elif new_pwd != confirm_pwd:
                st.error("两次输入的密码不一致")
            else:
                try:
                    api_post("/api/auth/register", {"username": new_user.strip(), "password": new_pwd})
                    st.success("注册成功！请切换到「登录」标签页登录。")
                except RuntimeError as e:
                    st.error(str(e))


# ----------------------------------------------------------------------
# 页面 1：记账
# ----------------------------------------------------------------------
def page_add(df):
    st.header("📝 记账")

    with st.form("add_form", clear_on_submit=True):
        c1, c2, c3 = st.columns(3)
        # value=None 让输入框初始为空，避免预填 0.00 还要手动删除
        amount = c1.number_input("金额（元）", min_value=0.0, step=0.5,
                                 format="%.2f", value=None)
        category = c2.selectbox("类别", CATEGORIES)
        platform = c3.selectbox("支付平台", PLATFORMS)

        c4, c5, c6 = st.columns(3)
        bill_date = c4.date_input("消费日期", value=date.today())
        bill_hour = c5.slider("消费时间（小时）", 0, 23, 12)
        mood = c6.selectbox("消费心情", MOODS)

        remark = st.text_input("备注（可选）")
        submitted = st.form_submit_button("保存这笔消费", type="primary")

    if submitted:
        if amount is None or amount <= 0:
            st.error("请输入大于 0 的金额")
        else:
            consume_time = f"{bill_date.strftime('%Y-%m-%d')} {bill_hour:02d}:00:00"
            try:
                api_post("/api/consume/add", {
                    "user_id": st.session_state["user_id"],
                    "amount": float(amount),
                    "category": category,
                    "platform": platform,
                    "consume_time": consume_time,
                    "mood": mood,
                    "remark": remark.strip(),
                })
                st.success("已保存到数据库 ✅")
                st.rerun()
            except RuntimeError as e:
                st.error(str(e))

    st.divider()
    st.subheader("📋 历史明细")

    if df.empty:
        st.info("还没有记录，先在上面记一笔吧。")
        return

    show = df[["date", "hour", "amount", "category", "platform", "mood", "remark"]].copy()
    show.columns = ["日期", "时间", "金额(元)", "类别", "平台", "心情", "备注"]
    show["时间"] = show["时间"].apply(lambda h: f"{int(h):02d}:00")
    st.dataframe(show, use_container_width=True)

    # 修改 / 删除
    with st.expander("✏️ 修改或删除某笔记录"):
        ids = df["id"].tolist()
        action = st.radio("选择操作", ["修改", "删除"], horizontal=True, key="edit_action")

        if action == "修改":
            sel_id = st.selectbox(
                "选择要修改的记录 ID", ids,
                format_func=lambda x: f"#{x}", key="edit_id"
            )
            row = df[df["id"] == sel_id].iloc[0]
            with st.form("edit_form"):
                e_amount = st.number_input("金额（元）", min_value=0.0, step=0.5,
                                          value=float(row["amount"]), format="%.2f")
                e_cat = st.selectbox("类别", CATEGORIES,
                                     index=CATEGORIES.index(row["category"]) if row["category"] in CATEGORIES else 0)
                e_plat = st.selectbox("平台", PLATFORMS,
                                      index=PLATFORMS.index(row["platform"]) if row["platform"] in PLATFORMS else 0)
                e_date = st.date_input("日期", value=row["date"])
                e_hour = st.slider("小时", 0, 23, int(row["hour"]) if pd.notna(row["hour"]) else 12)
                e_mood = st.selectbox("心情", MOODS,
                                      index=MOODS.index(row["mood"]) if row["mood"] in MOODS else 0)
                e_remark = st.text_input("备注", value="" if pd.isna(row["remark"]) else str(row["remark"]))
                if st.form_submit_button("保存修改", type="primary"):
                    try:
                        api_put(f"/api/consume/update/{sel_id}", {
                            "amount": float(e_amount),
                            "category": e_cat,
                            "platform": e_plat,
                            "consume_time": f"{e_date.strftime('%Y-%m-%d')} {e_hour:02d}:00:00",
                            "mood": e_mood,
                            "remark": e_remark.strip(),
                        })
                        st.success("修改成功 ✅")
                        st.rerun()
                    except RuntimeError as e:
                        st.error(str(e))
        else:
            del_id = st.selectbox(
                "选择要删除的记录 ID", ids,
                format_func=lambda x: f"#{x}", key="del_id"
            )
            confirm = st.checkbox("我确认删除这笔记录（不可恢复）")
            if st.button("删除", type="secondary"):
                if not confirm:
                    st.warning("请先勾选确认")
                else:
                    try:
                        api_delete(f"/api/consume/delete/{del_id}")
                        st.success("已删除 ✅")
                        st.rerun()
                    except RuntimeError as e:
                        st.error(str(e))


# ----------------------------------------------------------------------
# 页面 2：预警中心
# ----------------------------------------------------------------------
def page_warning(df):
    st.header("⚠️ 预警中心")
    month = month_picker()

    # 预算设置单独放在卡片里，避免藏在接口请求逻辑中
    with st.container(border=True):
        st.subheader("🎯 月度预算设置")
        budget = st.number_input(
            "月度预算（元）",
            min_value=0.0,
            step=100.0,
            key="monthly_budget",
        )
        st.caption("修改后，记账页顶部的预算余额会同步更新。")

    # 后端：大额 / 月末预测
    try:
        risk = api_get("/api/warning/risk", {
            "user_id": st.session_state["user_id"], "month": month
        })
        predict = api_get("/api/warning/predict", {
            "user_id": st.session_state["user_id"], "month": month, "budget": budget
        })
    except RuntimeError as e:
        st.error(str(e))
        return

    level = risk.get("level", "低风险")
    level_color = {"高风险": "🔴", "中风险": "🟡", "低风险": "🟢"}.get(level, "⚪")
    c1, c2, c3 = st.columns(3)
    c1.metric("风险等级", f"{level_color} {level}")
    c2.metric("当月总支出", f"¥{risk.get('month_total', 0):,.2f}")
    c3.metric("大额消费笔数(≥500)", risk.get("big_consume_count", 0))

    st.subheader("📈 月末支出预测")
    predict_total = predict.get("predict_total", 0)
    spent = predict.get("spent", 0)
    is_over = predict.get("is_over", False)
    st.metric("预计月末总支出", f"¥{predict_total:,.2f}",
              delta=f"预算 ¥{budget:,.0f}，{'超支' if is_over else '未超支'}")
    if budget > 0:
        st.progress(min(predict_total / budget, 1.0))
    st.caption(
        f"已记账 {predict.get('count', 0)} 笔，"
        f"当前记录到第 {predict.get('day_now', 0)} 天 / 当月共 {predict.get('day_total', 0)} 天。"
    )

    # 大额明细
    impulse = risk.get("impulse_detail", [])
    st.subheader("💸 大额消费明细（≥500 元）")
    if impulse:
        imp_df = pd.DataFrame(impulse)[["consume_time", "amount", "category", "mood", "remark"]]
        imp_df.columns = ["时间", "金额", "类别", "心情", "备注"]
        st.dataframe(imp_df, use_container_width=True)
    else:
        st.info("本月没有 ≥500 元的大额消费。")

    # 前端三维度分析（内容 / 小额高频 / 冲动），数据来自账单列表
    st.divider()
    st.subheader("🧩 三维消费行为分析")
    month_df = df[df["month"] == month] if not df.empty else pd.DataFrame()
    if month_df.empty:
        st.info("本月暂无记录，无法计算三维指标。")
        return

    total_amount = month_df["amount"].sum()
    content_ratio = (
        month_df[month_df["category"].isin(["娱乐", "社交"])]["amount"].sum() / total_amount
        if total_amount > 0 else 0
    )
    small_ratio = (month_df["amount"] < 20).mean()
    impulse_mask = (month_df["hour"] >= 22) & (month_df["platform"] == "抖音直播")
    impulse_ratio = impulse_mask.mean()
    score = content_ratio * 0.4 + small_ratio * 0.3 + impulse_ratio * 0.3

    def bar(label, value, desc):
        st.write(f"**{label}**：{value:.0%}")
        st.progress(min(value, 1.0))
        st.caption(desc)

    bar("内容型消费占比（娱乐+社交）", content_ratio, "娱乐、社交支出占总支出的比例")
    bar("小额高频占比（单笔<20 元）", small_ratio, "小额消费笔数占比，反映碎片化消费")
    bar("冲动消费占比（22 点后抖音直播）", impulse_ratio, "深夜直播下单的笔数占比")

    if score >= 0.6:
        st.error(f"综合冲动指数 {score:.0%}，偏高，建议设置消费限额、关闭免密支付。")
    elif score >= 0.4:
        st.warning(f"综合冲动指数 {score:.0%}，中等，建议记账复盘、减少深夜下单。")
    else:
        st.success(f"综合冲动指数 {score:.0%}，较低，消费习惯整体可控。")


# ----------------------------------------------------------------------
# 页面 3：消费分析
# ----------------------------------------------------------------------
def page_analysis(df):
    st.header("📊 消费分析")
    month = month_picker()

    if df.empty:
        st.info("还没有数据，先去「记账」页添加记录。")
        return

    mdf = df[df["month"] == month]
    if mdf.empty:
        st.info(f"{month} 暂无消费记录。")
        return

    c1, c2, c3 = st.columns(3)
    c1.metric("当月总支出", f"¥{mdf['amount'].sum():,.2f}")
    c2.metric("消费笔数", len(mdf))
    c3.metric("平均单笔", f"¥{mdf['amount'].mean():,.2f}")

    st.subheader("类别占比")
    cat = mdf.groupby("category")["amount"].sum().reset_index()
    # 不指定颜色，使用 Plotly 默认高区分度配色（和旧版 app.py 一致）
    fig = px.pie(cat, names="category", values="amount", hole=0.4)
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("平台支出对比")
    plat = mdf.groupby("platform")["amount"].sum().reset_index()
    # 按平台分色，避免所有柱子同一个颜色
    fig2 = px.bar(plat, x="platform", y="amount", text="amount", color="platform")
    fig2.update_layout(showlegend=False)
    st.plotly_chart(fig2, use_container_width=True)

    st.subheader("每日支出趋势")
    daily = mdf.groupby("date")["amount"].sum().reset_index()
    fig3 = px.line(daily, x="date", y="amount", markers=True,
                   color_discrete_sequence=["#6d28d9"])
    st.plotly_chart(fig3, use_container_width=True)

    st.subheader("小额高频消费（单笔 < 20 元）")
    small = mdf[mdf["amount"] < 20]
    st.metric("小额笔数", len(small))
    if not small.empty:
        sdf = small[["date", "hour", "amount", "category"]].copy()
        sdf.columns = ["日期", "时间", "金额", "类别"]
        sdf["时间"] = sdf["时间"].apply(lambda h: f"{int(h):02d}:00")
        st.dataframe(sdf, use_container_width=True)


# ----------------------------------------------------------------------
# 页面 4：月度报告
# ----------------------------------------------------------------------
def page_report(df):
    st.header("📄 月度消费报告")
    month = month_picker()

    try:
        rep = api_get("/api/report/monthly", {
            "user_id": st.session_state["user_id"], "month": month
        })
    except RuntimeError as e:
        st.error(str(e))
        return

    c1, c2, c3 = st.columns(3)
    c1.metric("当月总支出", f"¥{rep.get('total', 0):,.2f}")
    c2.metric("消费笔数", rep.get("count", 0))
    c3.metric("花钱最多类别", rep.get("top_category", "无"))

    st.subheader("消费性格画像")
    st.info(rep.get("portrait", "暂无"))

    mdf = df[df["month"] == month] if not df.empty else pd.DataFrame()
    st.subheader("当月明细")
    if mdf.empty:
        st.info("本月暂无明细。")
        return

    out = mdf[["date", "hour", "amount", "category", "platform", "mood", "remark"]].copy()
    out.columns = ["日期", "时间", "金额(元)", "类别", "平台", "心情", "备注"]
    out["时间"] = out["时间"].apply(lambda h: f"{int(h):02d}:00")
    st.dataframe(out, use_container_width=True)

    csv = out.to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        "⬇️ 导出本月 CSV", csv,
        file_name=f"消费明细_{month}.csv", mime="text/csv"
    )


# ----------------------------------------------------------------------
# 主流程
# ----------------------------------------------------------------------
def main():
    # 刷新后 session 会清空；如果网址里有记住我的令牌，先向后端校验恢复登录
    if "user_id" not in st.session_state:
        token = st.query_params.get("token")
        if token:
            try:
                verify = api_get("/api/auth/verify", {"token": token})
                st.session_state["user_id"] = verify["user_id"]
                st.session_state["username"] = verify.get("username", "")
                st.rerun()
            except RuntimeError:
                # 令牌过期或无效：清掉网址里的令牌，回到登录页
                clear_token()
        login_view()
        st.stop()

    # 本月预算默认 5000；预警中心修改后会同步到顶部卡片
    if "monthly_budget" not in st.session_state:
        st.session_state.monthly_budget = 5000.0

    # 侧边栏
    with st.sidebar:
        st.title("💰 消费预警")
        st.write(f"当前用户：**{st.session_state.get('username', '')}**")
        st.caption(f"用户 ID：{st.session_state['user_id']}")

        st.markdown('<div class="nav-section-title">🧭 功能导航</div>', unsafe_allow_html=True)
        page = st.radio(
            "功能导航",
            ["📝 记账", "⚠️ 预警中心", "📊 消费分析", "📄 月度报告"],
            label_visibility="collapsed",
            horizontal=False,
            key="nav_page",
        )

        try:
            summary = api_get("/api/consume/summary", {"user_id": st.session_state["user_id"]})
            st.metric("累计支出", f"¥{summary.get('total_amount', 0):,.2f}")
            st.metric("累计笔数", summary.get("total_count", 0))
            st.success("后端已连接")
        except RuntimeError:
            st.error("后端未连接")

        if st.button("退出登录"):
            st.session_state.pop("user_id", None)
            st.session_state.pop("username", None)
            clear_token()
            st.rerun()

    # 拉取账单（失败则给出提示并停止）
    try:
        df = get_records()
    except RuntimeError as e:
        st.error(str(e))
        st.stop()

    # 实时统计本月已花金额，并计算预算余额
    if df.empty or "month" not in df.columns:
        month_spent = 0.0
    else:
        current_month = datetime.now().strftime("%Y-%m")
        month_spent = float(
            df.loc[df["month"] == current_month, "amount"].sum()
        )

    budget = float(st.session_state.get("monthly_budget", 0.0) or 0.0)
    remaining = budget - month_spent
    used_ratio = (month_spent / budget * 100) if budget > 0 else 0.0
    bar_width = min(used_ratio, 100)
    bar_color = (
        "linear-gradient(90deg, #7c3aed 0%, #a78bfa 100%)"
        if remaining >= 0
        else "linear-gradient(90deg, #dc2626 0%, #f87171 100%)"
    )

    if remaining >= 0:
        balance_text = f"¥{remaining:,.2f}"
        status_text = "预算内"
    else:
        balance_text = f"超支 ¥{abs(remaining):,.2f}"
        status_text = "已超支"

    # 预算卡片只在“记账”页显示，占内容区一半宽度
    if page.startswith("📝"):
        budget_col, _ = st.columns([1, 1], gap="large")
        with budget_col:
            st.markdown(
                f"""
                <div class="budget-card">
                    <div class="budget-label">本月预算余额 · {status_text}</div>
                    <div class="budget-value">{balance_text}</div>
                    <div class="budget-sub">
                        已花 ¥{month_spent:,.2f} / 预算 ¥{budget:,.0f} · 已用 {used_ratio:.1f}%
                    </div>
                    <div class="budget-progress">
                        <div class="budget-progress-bar" style="width: {bar_width:.1f}%; background: {bar_color};"></div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            # 记账页直接修改预算，不用再跳到预警中心
            if st.button("✏️ 修改本月预算", key="open_budget_editor", use_container_width=True):
                # 输入框默认留空，避免用户先手动删除旧数字
                st.session_state["budget_editor_value"] = None
                st.session_state["budget_editor_open"] = True

            if st.session_state.get("budget_editor_open"):
                with st.container(border=True):
                    st.caption(
                        f"当前预算为 ¥{budget:,.2f}。输入新金额后保存，"
                        "顶部余额卡片和预警中心会同步更新。"
                    )
                    new_budget = st.number_input(
                        "月度总预算（元）",
                        min_value=0.0,
                        step=100.0,
                        value=None,
                        placeholder=f"当前预算：¥{budget:,.0f}",
                        key="budget_editor_value",
                    )
                    save_col, cancel_col = st.columns(2)
                    if save_col.button("保存预算", type="primary", use_container_width=True):
                        if new_budget is None:
                            st.warning("请先输入新的预算金额。")
                        else:
                            st.session_state.monthly_budget = float(new_budget)
                            st.session_state["budget_editor_open"] = False
                            st.success("预算已更新 ✅")
                            st.rerun()
                    if cancel_col.button("取消", use_container_width=True):
                        st.session_state["budget_editor_open"] = False
                        st.session_state["budget_editor_value"] = None
                        st.rerun()

    if page.startswith("📝"):
        page_add(df)
    elif page.startswith("⚠️"):
        page_warning(df)
    elif page.startswith("📊"):
        page_analysis(df)
    else:
        page_report(df)


if __name__ == "__main__":
    main()
