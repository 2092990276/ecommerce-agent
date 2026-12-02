# 🤖 电商售后智能 Agent 系统

基于 **LangChain v1 + FastAPI + MySQL + Streamlit** 构建的全栈智能售后 Agent 演示项目。

## 📸 项目演示

![demo](./demo.png)
## 💾 多轮对话持久化
*(展示 MySQL `chat_history` 表，证明服务重启后记忆不丢失)*
![database](./chat_history.png)

### 📦 业务数据表 (Orders & Tickets)
*(Agent 通过 Tool Calling 直接操作业务库)*
![orders](./orders.png)
![tickets](./tickets.png)

## 🏗️ 核心架构

- **前端 (UI)**：Streamlit 搭建的聊天交互界面，支持多轮对话。
- **后端 (API)**：FastAPI 提供标准 HTTP 接口，实现前后端解耦。
- **Agent 核心**：基于 LangChain `create_agent`，结合自定义 `@tool` 实现工具编排。
- **数据持久化**：MySQL 存储业务数据（订单、工单）及多轮对话历史。

## ✨ 核心特性

1. **多工具智能编排 (Tool Calling)**：支持查单、模糊搜、建工单三合一。
2. **多会话隔离记忆 (Session)**：基于 `session_id` 实现多用户对话隔离。
3. **持久化上下文**：对话历史落库，服务重启不丢失；通过 MySQL `LIMIT` 滑动窗口截断上下文，防止 Token 溢出。
4. **安全与一致性**：参数化查询防 SQL 注入，写操作（建单）加入前置校验与事务回滚。
5. **防幻觉机制**：基于 `Pydantic` 约束入参，结合 `System Prompt` 严格规范模型行为。

## 🚀 本地运行指南

### 1. 环境准备
```bash
pip install -r requirements.txt
```
### 2. 环境变量配置
在根目录新建 .env 文件，填入你的配置（参考 .env.example）：
```text
ZHIPUAI_API_KEY=your_api_key
ZHIPUAI_BASE_URL=your_base_url

MYSQL_HOST=localhost
MYSQL_USER=root
MYSQL_PASSWORD=your_password
MYSQL_DATABASE=agent_db
```
### 3. 数据库初始化
请在 MySQL 中执行以下 SQL 建表：
```sql
CREATE DATABASE IF NOT EXISTS agent_db;
USE agent_db;
CREATE TABLE orders (order_id VARCHAR(50) PRIMARY KEY, product_name VARCHAR(100), status VARCHAR(50));
CREATE TABLE tickets (id INT AUTO_INCREMENT PRIMARY KEY, order_id VARCHAR(50), reason VARCHAR(255), created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE chat_history (id INT AUTO_INCREMENT PRIMARY KEY, session_id VARCHAR(50), role VARCHAR(20), content TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
```
### 4. 启动服务
启动后端：
```bash
uvicorn main:app
```
启动前端：
```bash
streamlit run app_ui.py
```
