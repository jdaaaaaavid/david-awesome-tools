---
description: 将本地已有的多次提交合并为一次本地提交，提交完成后上传到远程仓库。使用 /david_git_push
---

# David Git Push 命令

将本地已有的多次提交合并为一次本地提交，并推送到远程仓库。

## 用法

```bash
/david_git_push
```

## 功能说明

1. **检查提交数量**：获取当前分支领先远程的提交数量
2. **合并提交**：如果本地提交数 > 1，使用 `git reset --soft` 合并为一次提交
3. **推送远程**：将合并后的提交推送到远程仓库

## 工作流程

```
┌─────────────────────────────────────────────────────────────────┐
│                     /david_git_push 执行流程                     │
├─────────────────────────────────────────────────────────────────┤
│  1. 检查当前分支和远程追踪关系                                    │
│                                                                 │
│  2. 获取本地领先远程的提交数 (AHEAD_COUNT)                        │
│                                                                 │
│  3. 判断提交数量：                                               │
│     ├─ AHEAD_COUNT = 0 → 提示"没有需要推送的提交"并退出          │
│     ├─ AHEAD_COUNT = 1 → 直接执行 git push                       │
│     └─ AHEAD_COUNT > 1 → 执行合并流程                            │
│                                                                 │
│  4. 合并多个提交：                                               │
│     ├─ 显示本地提交列表 (git log --oneline)                      │
│     ├─ 执行 git reset --soft @{u}  （保留所有更改到暂存区）       │
│     └─ 执行 git commit 创建新提交                                │
│                                                                 │
│  5. 推送到远程：git push                                         │
│                                                                 │
│  6. 完成提示                                                     │
└─────────────────────────────────────────────────────────────────┘
```

## 使用示例

### 场景1：有3个本地提交需要合并

```bash
$ git log --oneline
abc1234 修复边界条件
def5678 添加错误处理
ghi9012 实现核心功能

$ /david_git_push
[INFO] 当前分支: main
[INFO] 发现 3 个本地提交，准备合并...

本地提交列表：
abc1234 修复边界条件
def5678 添加错误处理
ghi9012 实现核心功能

[INFO] 执行 git reset --soft 合并提交...
[INFO] 推送到远程仓库...

[OK] 完成！已将 3 个本地提交合并为1个提交并推送
```

### 场景2：只有1个本地提交

```bash
$ /david_git_push
[INFO] 当前分支: main
[INFO] 只有1个本地提交，直接推送...
[OK] 推送完成
```

### 场景3：没有本地提交

```bash
$ /david_git_push
[INFO] 当前分支: main
[INFO] 没有需要推送的本地提交
```

## 合并提交信息格式

合并后的提交信息包含原始提交列表：

```
合并本地 N 个提交

原始提交列表：
- 修复边界条件
- 添加错误处理
- 实现核心功能

Co-Authored-By: Claude Opus 4.6 <noreply@anthropic.com>
```

## 注意事项

- **仅适用于未推送的提交**：此命令只合并本地尚未推送到远程的提交
- **不会丢失代码**：使用 `git reset --soft` 保留所有更改在暂存区
- **单提交直接推送**：如果只有1个本地提交，直接推送不合并
- **需要远程追踪**：当前分支必须设置了上游分支（upstream）

## 命令实现

```bash
#!/bin/bash

set -e

# 获取当前分支名
CURRENT_BRANCH=$(git branch --show-current)
echo "[INFO] 当前分支: $CURRENT_BRANCH"

# 检查是否有远程分支追踪
if ! git rev-parse --abbrev-ref --symbolic-full-name @{u} > /dev/null 2>&1; then
    echo "[ERROR] 当前分支没有追踪远程分支"
    echo "[INFO] 请先设置上游分支: git branch --set-upstream-to=origin/$CURRENT_BRANCH"
    exit 1
fi

# 获取本地领先远程的提交数
AHEAD_COUNT=$(git rev-list --count @{u}..HEAD 2>/dev/null || echo "0")

if [ "$AHEAD_COUNT" -eq "0" ]; then
    echo "[INFO] 没有需要推送的本地提交"
    exit 0
fi

if [ "$AHEAD_COUNT" -eq "1" ]; then
    echo "[INFO] 只有1个本地提交，直接推送..."
    git push
    echo "[OK] 推送完成"
    exit 0
fi

echo ""
echo "[INFO] 发现 $AHEAD_COUNT 个本地提交，准备合并..."
echo ""
echo "本地提交列表："
git log --oneline @{u}..HEAD
echo ""

# 生成合并提交信息
COMMIT_MSG="合并本地 $AHEAD_COUNT 个提交

原始提交列表：
$(git log --format='- %s' @{u}..HEAD)

Co-Authored-By: Claude Opus 4.6 <noreply@anthropic.com>"

# 软重置到远程分支状态，保留所有更改在暂存区
echo "[INFO] 执行 git reset --soft 合并提交..."
git reset --soft @{u}

# 创建新的合并提交
echo "$COMMIT_MSG" | git commit -F -

# 推送到远程
echo "[INFO] 推送到远程仓库..."
git push

echo ""
echo "[OK] 完成！已将 $AHEAD_COUNT 个本地提交合并为1个提交并推送"
```
