# Web Viewer

只读中文 Web 查看器，用于浏览 Markdown 记忆库。

## Run

```bash
MEMORY_VAULT_ROOT=../vault-template python server.py
```

打开：

```text
http://127.0.0.1:8088
```

## Environment

```text
MEMORY_VAULT_ROOT  vault 路径，默认 ../vault-template
MEMORY_WEB_HOST    监听地址，默认 127.0.0.1
MEMORY_WEB_PORT    端口，默认 8088
```

默认只监听本机。若要公开访问，请先加认证和 HTTPS。

