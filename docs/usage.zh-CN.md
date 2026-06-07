# 使用说明

## 三层模型

```text
人看：Obsidian 打开 Markdown vault。
MCP 接：MCP server 暴露 vault 文件读写能力。
Agent 写：agent 按协议读取、检索、更新 Markdown。
```

## 第一次看哪些文件

```text
00_System/Memory-Index.md
10_Profile/Preferences.md
20_Projects/Project-Index.md
40_Episodes/Episode-Log.md
```

## 新会话入口

agent 读取通用记忆后，先问：

```text
这是新项目还是旧项目？
```

如果是新项目：

```text
询问项目名称
创建 20_Projects/<project-name>/
创建 Project-Memory.md / Decisions.md / Notes.md
更新 Project-Index.md
追加 Episode-Log.md
停止读取旧项目记忆
```

如果是旧项目：

```text
询问项目名称
只读取通用记忆和指定项目记忆
不读取其他无关项目
```

## 同步建议

推荐用 Git 私有或公开仓库同步 Markdown vault。

```bash
git pull
# 使用 agent 更新记忆
git add .
git commit -m "Update memory"
git push
```

