# Agent Memory Markdown

纯 Markdown 的 agent 长期记忆系统模板。

核心组合：

- Agent：按协议读取、检索、写回长期记忆。
- MCP：只提供文件读写和搜索能力。
- Obsidian：人类查看、编辑、审计 Markdown 记忆库。
- Web Viewer：可选，用浏览器查看 vault 内容。

## 目标

把长期记忆从隐藏模型状态变成可读、可改、可迁移、可版本控制的 Markdown 文件。

## 目录

```text
vault-template/
  00_System/      系统规则
  10_Profile/     用户画像与偏好
  20_Projects/    项目记忆
  30_Knowledge/   可复用知识
  40_Episodes/    事件日志
  90_Templates/   模板
web-viewer/       可选中文浏览器查看器
docs/             文档
```

## 使用方式

1. 复制 `vault-template/` 到你的 Obsidian vault。
2. 让 MCP 文件系统服务只授权访问这个 vault 根目录。
3. 让 agent 每次先读 `00_System/Memory-Index.md`。
4. 让 agent 按 `00_System/Agent-Memory-Protocol.md` 写回长期记忆。

## 最小 MCP 能力

```text
list_dir(path)
read_file(path)
write_file(path, content)
append_file(path, content)
search(query, path?)
rename_file(old_path, new_path)
```

## 可选 Web Viewer

```bash
cd web-viewer
MEMORY_VAULT_ROOT=../vault-template python server.py
```

打开：

```text
http://127.0.0.1:8088
```

## 不保存什么

- 密码
- token
- 私钥
- 账号恢复信息
- 未授权保存的敏感个人信息
- 一次性聊天记录全文

## License

MIT

