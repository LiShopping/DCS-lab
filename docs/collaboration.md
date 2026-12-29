# 从认领到交接

[工程入口](../README.md) · [两人任务表](../STATUS.md#两人任务表) · [模型索引](../blender/README.md) · [认领已有任务](https://github.com/LiShopping/DCS-lab/issues) · [新增任务](https://github.com/LiShopping/DCS-lab/issues/new/choose)

项目 1.0 保留 T7 双桌试摆和独立的第 22 版规划，详见[项目状态](../STATUS.md)。接受邀请后使用同一个仓库，分别在自己的本地工作。双方自己登录 GitHub，无需共享账号、密钥或本机配置。

## 1　先认领文件

先看已有 Issue 的 Assignees、最新评论和关联 PR。确认同一路径无人占用，再在原 Issue 留言认领，可用时把自己设为 Assignee。重复认领时先协调。**一个二进制文件同一时间只交给一位编辑者。** 这是团队约定，普通 Git 不自动锁文件。

> 我接手这项任务。基准提交为 `<短号>`，计划修改 `<文件路径或只读>`。完成后请另一位成员按 `<视图或验收条件>` 复核。

**[#2 设备排布](https://github.com/LiShopping/DCS-lab/issues/2) 等待负责人确认。** [第 22 版的俯视图和变化说明](https://github.com/LiShopping/DCS-lab/issues/2#issuecomment-8171673756)已提交。补充复核可在原 Issue 进行，保持主场景只读。

下文以 [#3 汇报叙事](https://github.com/LiShopping/DCS-lab/issues/3) 为例。等 #2 确认后再开始。其他需要提交文件的任务按各自的 Issue 调整路径和检查方式。

## 2　克隆并开短分支

接受邀请后直接克隆项目仓库。已有副本时跳过前两行，在仓库根目录先检查工作区和远端。下方分支命令用于普通 Git 终端。使用有独立工作区要求的 Agent 时，按其工作区约定创建分支。

```bash
git clone https://github.com/LiShopping/DCS-lab.git
cd DCS-lab
git status --short --branch
git remote -v
git fetch origin
git switch --no-track -c report/issue-3-narrative origin/main
```

只在工作区干净且 `origin` 指向 `LiShopping/DCS-lab` 时继续。已有同名分支先核对是否为此前任务。邀请尚未生效时也能先克隆和做只读检查。外部贡献者没有写权限时可从自己的 Fork 发起 PR。

## 3　编辑和复核

以 #3 为例，先对照[35 幕讲解](film/report-v1.0/stops.md)复核实际内容。若仍按原任务提交 `docs/film/brief.md`，请引用 #2 确认的版本，写清核心结论、讲述顺序、依据和待确认项。检查文档链接和下方暂存范围。截图与 Issue 同样公开。

```bash
git status --short --branch
git add -- docs/film/brief.md
git diff --cached --name-status
git diff --cached --check
bash scripts/check-staged.sh
```

- 后续如有模型任务，使用 Blender 4.5 LTS，保留相对链接、集合名称、原点和单位。请勿把内部工程直接另存到仓库，保存前检查文件浏览器记录、外链、已打包数据、文本块、标签和自定义属性。
- 模型任务运行[场景检查](../README.md#检查与预览)，预期看到三行 `PASS`。检查覆盖相对依赖、T7 摆位、绘生主平台与空架隐藏、设备落地与桌面支承、主要设备的静态包围盒。重开后对照全景与俯视图。美术质量与实际安装条件需另行核实。
- 暂存检查只核对文件大小和部分路径。超过 50 MiB 时优先精简或拆分，超过 100 MiB 时检查会失败。不要强制添加忽略文件。文档改动可只做链接和暂存检查。
- 只暂存本次认领的路径。试验预览附在 PR，保留原渲染于本地。两人都在推进任务时，负责人统一维护 [STATUS](../STATUS.md)，减少同时编辑。模型基线发生变化时一并复核索引和首页预览。

## 4　提交 PR

```bash
git commit -m "依据确认的设备排布整理汇报主线与进展依据"
git push -u origin report/issue-3-narrative
```

在 GitHub 以 `LiShopping/DCS-lab:main` 为目标创建 PR，填写[审阅模板](../.github/pull_request_template.md)。在说明中写 `Refs #3`，列出复核人，附布局确认记录和文档检查结果。日常改动由另一位成员复核，项目负责人决定合入。遵循本次授权范围。

### PR 进度同步

**提出 PR 的成员负责同步原 Issue。** 读者打开 Issue 就能看到最新交付、复核依据和下一步。仅在 PR 中提到任务编号无法交代验收进展。

| 时点 | 谁来做 | 要记录或核对的内容 |
| --- | --- | --- |
| 发起 PR | 提交人 | 取得 PR 链接后，在对应 Issue 写一条进展。回读确认，将该评论的链接填回 PR，再勾选相应检查项 |
| 实质修订 | 提交人 | 版本、范围、预览、检查结果或待确认项变化时更新自己的进展，保持原链接可用。保留他人的意见和历史决定 |
| 请求合入前 | 复核人 | 打开链接，对照 PR 的当前提交和验收条件。版本不符或记录缺失时，请提交人补齐后再确认 |
| 合入或撤回 | 负责人 | 在原 Issue 记录主线提交或撤回原因、剩余事项和文件占用，按验收结果决定是否关闭。同步更新任务表 |

一份 PR 涉及多个任务时，分别写明它推进了哪一条验收条件。以下内容可直接填入 Issue 评论，附图使用可公开的版本。

```text
进展 · <待复核 / 待确认 / 已合入仍有待办 / 已撤回>
PR <链接> · 已验证提交 <短号>
本次交付与验收项 · <文件、预览或对照链接>
复核结果 · <已通过的检查、未覆盖的范围>
下一步 · <待确认事项、负责人、仍占用的文件>
```

布局选定、叙事与事实表述要由负责人在原 Issue 确认。此类 PR 用普通引用，避免在说明或提交消息中使用自动关单关键词。只有合入默认分支即可满足全部验收条件且获准关闭时，才可使用 [`Closes #编号`](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/linking-a-pull-request-to-an-issue)。计划取消或被替代时，说明替代成果和未验收范围，经确认后按“不再计划”关闭。

以上是团队复核步骤。Agent 若缺少某项写入授权，应提供对应草稿并标为待同步。超时先核对远端记录，避免重复评论。

若两人同时修改了同一 `.blend`，先分别保留两个分支的文件。由文件负责人用 Blender 比较并整合所需集合，重新验证后更新 PR。不要文本合并或直接覆盖另一份文件。

## 5　交接和释放

暂停时在原 Issue 说明未完成事项和是否继续占用，PR 中保留交接链接。确认不再编辑后释放对应文件。开始下一项任务前，先核对上游任务的验收结论与已合入的文件，不能仅凭 Issue 编号判断已经完成。

```text
任务与负责人
分支 / PR / 已验证的提交
改过的文件与仍占用的文件
从哪个工程、视图层、机位看，预期有什么变化
已通过的检查、预览和已知限制
待确认的决定、接手角色和第一步
```
