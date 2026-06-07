# Retrieval Rules

这些规则帮助 agent 在有限上下文中取回正确记忆。

## Retrieval Priority

1. Project Gate 的用户回答：新项目或旧项目。
2. 用户指定的项目名称。
3. 用户长期偏好和约束。
4. 指定项目对应的项目记忆。
5. 与指定项目直接相关的可复用知识笔记。
6. 必要时才读取该项目相关 episode。

在 Project Gate 完成前，不得读取具体项目记忆。

## Load Budget

默认只加载：

- 1 个 index。
- 2 个 profile/preference 文件。
- 1 个指定项目文件或项目文件夹。
- 1 到 5 个知识笔记。
- 必要时读取该项目相关 episode。

不要把整个 vault 塞进上下文。
不要同时加载多个无关项目。

