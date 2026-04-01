# TrashCerebra

TrashCerebra 已按 `doc/architecture_and_prompt.md` 搭建为可运行 Demo。

## 已实现内容

- 完整模块骨架：`cerebra/`
- 异步事件总线、模块生命周期、模块注册中心
- Vosk 流式 ASR 模块
- 小脑快环：`skill_router`、`text_policy`、`tool_executor`
- 脑慢环：`llm_brain` + pgvector RAG 检索
- 可替换输出层：Dummy TTS + Sambert 占位
- 数据库迁移脚本与 SQL 基础结构
- 基础单元测试

## 本地 Python 环境（必须）

1. 在仓库根目录创建并激活虚拟环境：

	```powershell
	python -m venv .venv
	.\.venv\Scripts\Activate.ps1
	```

2. 安装依赖（已提供 requirements.txt）：

	```powershell
	python -m pip install -U pip
	python -m pip install -r requirements.txt
	```

说明：`bin/run_server.py` 会优先使用 `.venv\Scripts\python.exe` 启动服务。

## Docker Compose（PostgreSQL + pgvector）

1. 启动数据库容器：

	```powershell
	docker compose up -d
	```

2. 等待健康检查通过后初始化业务表：

	```powershell
	.\.venv\Scripts\python.exe bin/init_db.py
	```

`docker-compose.yml` 使用 `ankane/pgvector:pg16`，并自动执行 `docker/postgres-init/01-init.sql` 创建 `vector` 扩展。

## OpenAI 风格 API（第三方供应商）

本项目使用 OpenAI 兼容协议，但模型供应方可以不是 OpenAI。请在 `cerebra/.env` 中配置：

- `BRAIN_PROVIDER`：供应商标识（例如 custom-openai-compatible）
- `BRAIN_BASE_URL`：供应商的 OpenAI 兼容网关地址
- `BRAIN_API_KEY`：对应密钥
- `BRAIN_MODEL`：供应商提供的模型名称

## 启动 Demo

1. 复制配置模板并填写参数：

	```powershell
	Copy-Item cerebra/.env.example cerebra/.env
	```

2. 启动服务：

	```powershell
	.\.venv\Scripts\python.exe bin/run_server.py
	```

## 项目结构

- `cerebra/`：核心实现
- `bin/`：启动、初始化、文档导入脚本
- `sql/`：SQL 脚本
- `docker/`：数据库容器初始化脚本
- `doc/architecture_and_prompt.md`：架构说明

## 说明

- 当前 TTS 先采用稳定占位实现，保证链路可跑。
- 下一步可以在 `output/sambert_tts.py` 中接入 ModelScope Sambert 真实推理。