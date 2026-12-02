import os
import pymysql
import logging
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.chat_models import init_chat_model
from langchain_core.tools import tool
from langchain_core.messages import HumanMessage, AIMessage

load_dotenv(override=True)
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

ZHIPUAI_API_KEY = os.getenv("ZHIPUAI_API_KEY")
ZHIPUAI_BASE_URL = os.getenv("ZHIPUAI_BASE_URL")
# 1. 模型初始化
model=init_chat_model(
    model="glm-4-flash",
    model_provider="openai",
    api_key=ZHIPUAI_API_KEY,
    base_url=ZHIPUAI_BASE_URL,
)
#  2. 数据库配置
DB_CONFIG = {
    "host": os.getenv("MYSQL_HOST", "localhost"),
    "user": os.getenv("MYSQL_USER", "root"),
    "password": os.getenv("MYSQL_PASSWORD"),  # 密码必须从环境变量读取
    "database": os.getenv("MYSQL_DATABASE", "agent_db"),
    "charset": "utf8mb4"
}
def get_db():
    """获取 MySQL 数据库连接"""
    return pymysql.connect(**DB_CONFIG)
@tool
def query_order(order_id: str) -> str:
    """
    查询订单状态。

    Args:
        order_id: 订单号（格式如 ORD-123）
    """
    conn = get_db()
    try:
        with conn.cursor() as cursor:
            sql = "SELECT product_name, status FROM orders WHERE order_id = %s"
            cursor.execute(sql, (order_id,))
            result = cursor.fetchone()

        if result:
            return f"订单 {order_id}: 商品为 {result[0]}，当前状态为：{result[1]}。"
        return f"未找到订单 {order_id}，请确认订单号是否正确。"
    except Exception as e:
        logger.error(f"查询订单失败: {e}")
        return "系统繁忙，查询订单失败，请稍后再试。"
    finally:
        conn.close()

@tool
def create_ticket(order_id: str, reason: str) -> str:
    """
    创建售后工单。

    Args:
        order_id: 订单号,
        reason: 售后原因
    """
    conn = get_db()
    try:
        with conn.cursor() as cursor:
            # 1. 校验订单是否存在
            cursor.execute("SELECT order_id FROM orders WHERE order_id = %s", (order_id,))
            if not cursor.fetchone():
                return f"错误：订单 {order_id} 不存在，无法创建工单。"

            # 2. 插入工单
            sql = "INSERT INTO tickets (order_id, reason) VALUES (%s, %s)"
            cursor.execute(sql, (order_id, reason))
            conn.commit()

        return f"成功为订单 {order_id} 创建了工单，原因：{reason}。客服将在24小时内联系您。"
    except Exception as e:
        conn.rollback()
        logger.error(f"创建工单失败: {e}")
        return "系统繁忙，创建工单失败，请稍后再试。"
    finally:
        conn.close()

@tool
def search_orders_by_product(keyword: str) -> str:
    """
    根据商品名称模糊查询订单。
    Args:
        keyword: 商品关键词（如 手机、耳机）"""
    conn = get_db()
    try:
        with conn.cursor() as cursor:
            # 使用 LIKE 模糊匹配商品名
            sql = "SELECT order_id, product_name, status FROM orders WHERE product_name LIKE %s"
            cursor.execute(sql, (f"%{keyword}%",))
            results = cursor.fetchall()

        if not results:
            return f"未找到包含“{keyword}”的订单。"

        # 拼接查询结果返回给模型
        response = f"找到 {len(results)} 条相关订单：\n"
        for row in results:
            response += f"- 订单号: {row[0]}, 商品: {row[1]}, 状态: {row[2]}\n"
        return response
    except Exception as e:
        logger.error(f"模糊查询失败: {e}")
        return "系统繁忙，查询失败。"
    finally:
        conn.close()

class SmartAssistant:
    """多功能智能助手"""
    def __init__(self):
        self.model=model
        self.tools=[
            query_order,
            create_ticket,
            search_orders_by_product
        ]
        system_prompt="""
        你是一个电商售后智能助手。
        你可以查询订单状态、按商品名模糊搜索订单、或者帮用户创建售后工单。
        如果用户提供了订单号，请直接调用工具查询，不要反问。
        如果用户问“买的什么”，请直接查询订单详情告诉用户商品名称。
        如果用户表达不清，请直接向用户澄清，禁止瞎猜
        注意：每次只能传一个关键词，如“手机”或“耳机”。如果用户想查多个商品，请多次调用此工具。"""
        self.agent=create_agent(
            model=self.model,
            tools=self.tools,
            system_prompt=system_prompt,
        )
        self.sessions={}

    def _get_history(self, session_id: str, limit: int = 10) -> list:
            """从 MySQL 读取最近的 N 条历史消息，并转换为 LangChain 消息格式"""
            conn = get_db()
            try:
                with conn.cursor() as cursor:
                    # 按时间倒序取最近的 limit 条，然后再正序排列
                    sql = "SELECT role, content FROM chat_history WHERE session_id = %s ORDER BY id DESC LIMIT %s"
                    cursor.execute(sql, (session_id, limit))
                    rows = cursor.fetchall()

                messages = []
                for row in reversed(rows):
                    role, content = row
                    if role == "user":
                        messages.append(HumanMessage(content=content))
                    elif role == "ai":
                        messages.append(AIMessage(content=content))
                return messages
            except Exception as e:
                logger.error(f"读取历史记录失败: {e}")
                return []
            finally:
                conn.close()

    def _save_message(self, session_id: str, role: str, content: str):
        """将单条消息存入 MySQL"""
        conn = get_db()
        try:
            with conn.cursor() as cursor:
                sql = "INSERT INTO chat_history (session_id, role, content) VALUES (%s, %s, %s)"
                cursor.execute(sql, (session_id, role, content))
                conn.commit()
        finally:
            conn.close()
    def chat(self,user_input:str,session_id: str = "default"):
        """对话接口"""
        self._save_message(session_id, "user", user_input)

        # 2. 从数据库加载最近的历史记录
        history_messages = self._get_history(session_id, limit=10)

        # 3. 调用 Agent
        result = self.agent.invoke({"messages": history_messages})


        # 4. 获取 AI 的最终回复
        last_ai_message = result["messages"][-1].content
        if not last_ai_message:
            last_ai_message = "抱歉，我暂时无法回答这个问题，请换个说法试试。"

        # 5. 将 AI 的回复存入数据库
        self._save_message(session_id, "ai", last_ai_message)

        return last_ai_message

if __name__=="__main__":
    assistant=SmartAssistant()
    while True:
        user_input=input("用户：")
        if user_input.lower()=="quit":
            print("再见")
            break
        if not user_input.strip():
            continue
        response =assistant.chat(user_input)
        print(f"助手：{response}")