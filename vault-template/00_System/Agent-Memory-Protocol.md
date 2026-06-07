# Agent Memory Protocol

这个协议约束 agent 如何读写长期记忆。

## Start Session

Agent 在处理新任务前执行：

1. 读取 `00_System/Memory-Index.md`。
2. 读取 index 里 `Always Read` 的文件。
3. 执行 Project Gate：向用户提问“这是新项目还是旧项目？”
4. 在用户回答前，不得搜索或加载任何具体项目记忆。
5. 如果是新项目，执行 New Project Flow。
6. 如果是旧项目，执行 Existing Project Flow。
7. 只加载和当前任务直接相关的 Markdown。

## New Project Flow

1. 询问项目名称。
2. 根据项目名称创建安全的项目文件夹名。
3. 创建 `20_Projects/<project-name>/Project-Memory.md`。
4. 创建 `20_Projects/<project-name>/Decisions.md`。
5. 创建 `20_Projects/<project-name>/Notes.md`。
6. 更新 `20_Projects/Project-Index.md`。
7. 追加一条记录到 `40_Episodes/Episode-Log.md`。
8. 停止读取旧项目记忆。

## Existing Project Flow

1. 询问项目名称。
2. 在 `20_Projects/Project-Index.md` 中查找对应项目。
3. 只读取该项目对应的项目文件或项目文件夹。
4. 允许读取通用 profile、preferences、system rules。
5. 不得读取其他项目的记忆，除非用户明确要求跨项目参考。

## Writeback Rules

| Type | Destination | Write Mode |
| --- | --- | --- |
| Stable user fact | `10_Profile/User-Profile.md` | update section |
| Preference | `10_Profile/Preferences.md` | update section |
| Project state | `20_Projects/<project-name>/Project-Memory.md` | update |
| Reusable knowledge | `30_Knowledge/` | create atomic note |
| Decision | project `Decisions.md` | append decision |
| Event trace | `40_Episodes/Episode-Log.md` | append only |

## Memory Quality Filter

不要写入：

- 密码、token、私钥。
- 用户没有授权保存的敏感信息。
- 短期情绪或寒暄。
- 一次性操作细节。
- 明显不稳定、无来源、无法验证的猜测。
- 可以从代码库或文件系统直接重新获得的信息。

优先写入：

- 长期偏好。
- 反复出现的约束。
- 项目目标和当前状态。
- 重要决策和理由。
- 用户纠正过 agent 的地方。

## Conflict Handling

如果新记忆与旧记忆冲突：

1. 不要静默覆盖。
2. 在旧记录旁标注 `superseded_by`。
3. 在新记录中写明 `replaces`。
4. 如果无法判断，保留两者并标记 `needs_review: true`。

