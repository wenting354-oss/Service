# cerebra Demo

本目录是 `doc/architecture_and_prompt.md` 对应的可运行 Demo 实现。

## 本地环境启动

1. 使用项目本地虚拟环境（推荐）：

```powershell
python -m venv ..\.venv
..\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

2. 复制配置文件并填写关键参数：

```powershell
Copy-Item .env.example .env
```

3. 配置脑模块（OpenAI 风格协议，第三方供应商）：

- `BRAIN_PROVIDER`：供应商标识
- `BRAIN_BASE_URL`：供应商兼容网关地址
- `BRAIN_API_KEY`：密钥
- `BRAIN_MODEL`：模型名

4. 配置后端 API 与日志：

- `API_HOST`、`API_PORT`：后端接口监听地址
- `LOG_LEVEL`：日志等级（DEBUG/INFO/WARNING/ERROR）
- `LOG_FORMAT`：日志格式（text/json）

5. 配置 TTS：

- `TTS_PROVIDER=sambert`：启用真实 Sambert
- `TTS_MODEL_NAME`：Sambert 模型名称（ModelScope）

6. 运行：

```bash
python main.py
```

## 说明

- 已支持真实 Sambert 推理，加载失败时会自动降级为占位静音输出。
- PostgreSQL 与 pgvector 建议通过仓库根目录的 `docker-compose.yml` 启动。

## 后端 API

服务启动后会额外暴露后端接口（默认 `0.0.0.0:18080`）：

- `GET /health`：健康检查
- `GET /status`：系统状态（模块、事件总线、脑模型配置摘要）
- `GET /metrics`：监控指标（请求数、事件队列与处理计数）
