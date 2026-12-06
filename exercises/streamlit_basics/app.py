"""启动：python -m streamlit run exercises/streamlit_basics/app.py"""
import streamlit as st

st.set_page_config(page_title="Streamlit 基础练习")
st.title("Streamlit 基础练习")
st.header("文本、表格和输入控件")
st.write("下面的数据全部为虚构示例。")
st.table({"编号": ["demo_001", "demo_002"], "名称": ["学员 A", "学员 B"], "分数": [90, 85]})
nickname = st.text_input("练习昵称", value="示例用户")
st.write("当前昵称：", nickname)
password = st.text_input("练习密码（不保存、不回显）", type="password")
st.caption("已填写" if password else "未填写")
st.radio("喜欢的主题", ["Python", "自动化测试"])
