# 轻量级可配置 HTTP 转发网关

这是一个使用 Python 和 FastAPI 构建的轻量级、可配置的 HTTP 转发网关。它允许您通过简单的 Web 界面管理路由规则，将内网服务选择性地暴露给公网。

## 端口说明

- **转发端口 (8080):** 接收公网的 HTTP 请求，并根据路由规则转发到指定的内网服务。
- **管理端口 (7000):** 用于访问 Web 管理页面，以配置转发规则，默认仅绑定到 `127.0.0.1`。

## 快速启动

1. **安装依赖:**
   ```bash
   pip install -r requirements.txt
   ```

2. **启动应用:**
   ```bash
   python -m app.main
   ```

   应用启动后，你将看到类似以下的输出：
   ```
   INFO:     Uvicorn running on http://0.0.0.0:8080 (Press CTRL+C to quit)
   INFO:     Started reloader process [xxxxx] using statreload
   INFO:     Started server process [xxxxx]
   INFO:     Waiting for application startup.
   INFO:     Application startup complete.
   ```

## 使用说明

### Docker 使用

- 构建镜像
  ```bash
  docker build -t proxy-gateway .
  ```
- 启动容器
  ```bash
  docker run -d --name proxy-gateway --restart always -p 8080:8080 -p 7000:7000 proxy-gateway
  ```
- 提示
  - 镜像默认将管理端绑定到 `0.0.0.0`，映射 `7000` 后可直接访问管理界面。
  - 如需持久化规则文件，可挂载本地 `rules.json`：
    ```bash
    docker run -d --name proxy-gateway --restart always \
      -p 8080:8080 -p 7000:7000 \
      -v $(pwd)/rules.json:/app/rules.json:rw \
      proxy-gateway
    ```
  - 可选开启 Basic Auth：
    ```bash
    docker run -d --name proxy-gateway --restart always \
      -p 8080:8080 -p 7000:7000 \
      -e ADMIN_BASIC_AUTH_USER=admin -e ADMIN_BASIC_AUTH_PASS=secret \
      proxy-gateway
    ```

### 规则管理

- 访问 `http://127.0.0.1:7000` 进入管理后台。
- 在页面上，您可以：
    - 新增转发规则
    - 编辑现有规则
    - 删除规则
    - 启用或禁用规则
    - 设置规则优先级（数字越小优先级越高）

### 规则示例

假设您配置了以下规则：

- **源 URL (`source_url`):** `api.example.com/`
- **目标 URL (`target_url`):** `http://192.168.1.10:8081/`
- **描述:** 转发到内部用户服务

当一个公网请求 `https://api.example.com/api/user/list` 到达转发端口 `8080` 时，网关会将其转发到 `http://192.168.1.10:8081/api/user/list`。

### 示例规则文件

项目根目录包含 `rules.json`，默认内容如下：
```json
[
  {
    "id": "00000000-0000-0000-0000-000000000001",
    "source_url": "api.xxx.com",
    "target_url": "http://127.0.0.1:9000",
    "description": "示例：将 api.xxx.com 转发到本机9000端口",
    "enabled": true,
    "priority": 10
  }
]
```
管理页面的新增、编辑操作会直接写入该文件；系统会在每次使用前自动检测文件变更并热加载。

### 转发与超时

- 支持 `GET`、`POST` 方法。
- 保留原始请求头与主体，移除 `connection`、`transfer-encoding` 等逐跳头。
- 响应以流式传输返回。
- 默认超时 `10s`，可通过环境变量 `GATEWAY_TIMEOUT` 调整：
  ```bash
  GATEWAY_TIMEOUT=15 python -m app.main
  ```

### 管理端安全

- 管理端默认绑定到 `127.0.0.1:7000`，可通过 `ADMIN_BIND` 指定内网地址：
  ```bash
  ADMIN_BIND=192.168.1.100 python -m app.main
  ```
- 可选启用 Basic Auth：
  ```bash
  ADMIN_BASIC_AUTH_USER=admin ADMIN_BASIC_AUTH_PASS=secret python -m app.main
  ```

## 技术栈

- **后端:** Python, FastAPI
- **HTTP 客户端:** httpx
- **数据存储:** JSON 文件
- **前端:** Jinja2, HTML

## 使用场景

- 将不同域名或路径的公网请求路由到内网微服务。
- 本地开发时，把线上域名映射到本机服务做联调。
- 灰度发布，通过调整规则优先级和启用状态进行快速切换。
