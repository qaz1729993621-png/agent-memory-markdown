# Memory Index

这是 agent 进入 vault 时的第一站。不要在这里塞入大量正文，只维护入口和索引。

## Mandatory Boot Rule: Project Gate

Agent 读取本文件和 `Always Read` 的通用记忆后，必须先停止项目检索，并向用户提问：

```text
这是新项目还是旧项目？
```

- 如果用户回答“新项目”，agent 必须继续询问项目名称，然后在 `20_Projects/` 下创建新的项目文件夹和项目记忆文件，更新 `Project-Index.md`，追加 episode，然后停止读取旧项目记忆。
- 如果用户回答“旧项目”，agent 必须询问项目名称。用户给出项目名称后，agent 只能读取通用记忆和该项目对应的项目记忆。
- 在用户回答新项目或旧项目之前，agent 不得搜索或加载任何具体项目记忆。

## Always Read

- [[../10_Profile/User-Profile|User Profile]]
- [[../10_Profile/Preferences|Preferences]]
- [[Retrieval-Rules]]
- [[Agent-Memory-Protocol]]

## Active Areas

| Area | File | Status |
| --- | --- | --- |
| User profile | [[../10_Profile/User-Profile]] | template |
| Preferences | [[../10_Profile/Preferences]] | template |
| Projects | [[../20_Projects/Project-Index]] | template |
| Knowledge | [[../30_Knowledge/Knowledge-Index]] | template |
| Episodes | [[../40_Episodes/Episode-Log]] | append-only |

## Memory Tags

- `#memory/profile`
- `#memory/preference`
- `#memory/project`
- `#memory/knowledge`
- `#memory/decision`
- `#memory/episode`
- `#memory/deprecated`

