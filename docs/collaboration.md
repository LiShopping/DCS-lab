# 从认领到交接

[工程入口](../README.md) · [两人任务表](../STATUS.md#两人任务表) · [模型索引](../blender/README.md) · [认领已有任务](https://github.com/LiShopping/DCS-lab/issues) · [新增任务](https://github.com/LiShopping/DCS-lab/issues/new/choose)

本轮由负责人和一位受邀协作者共同完成。负责人保管总装和汇报口径，协作者做复现和镜头试验。接受邀请后使用同一个仓库，分别在自己的本地工作。双方自己登录 GitHub，无需共享账号、密钥或本机配置。

## 1　先认领文件

先看已有 Issue 的 Assignees、最新评论和关联 PR。确认同一路径无人占用，再在原 Issue 留言认领，可用时把自己设为 Assignee。重复认领时先协调。**一个二进制文件同一时间只交给一位编辑者。** 这是团队约定，普通 Git 不自动锁文件。

> 我接手这项任务。基准提交为 `<短号>`，计划修改 `<文件路径或只读>`。完成后请另一位成员按 `<视图或验收条件>` 复核。

首次复现按 [#1](https://github.com/LiShopping/DCS-lab/issues/1) 在 Issue 回复即可。以下步骤以协作者的 [#3 构图试验](https://github.com/LiShopping/DCS-lab/issues/3) 为例。其他任务替换分支、交付路径和检查方式。

## 2　克隆并开短分支

接受邀请后直接克隆项目仓库。已有副本时跳过前两行，在仓库根目录先检查工作区和远端。下方分支命令用于普通 Git 终端。使用有独立工作区要求的 Agent 时，按其工作区约定创建分支。

```bash
git clone https://github.com/LiShopping/DCS-lab.git
cd DCS-lab
git status --short --branch
git remote -v
git fetch origin
git switch --no-track -c visual/framing origin/main
```

只在工作区干净且 `origin` 指向 `LiShopping/DCS-lab` 时继续。已有同名分支先核对是否为此前任务。邀请尚未生效时也能先克隆和做只读检查。外部贡献者没有写权限时可从自己的 Fork 发起 PR。

## 3　编辑和复核

使用 Blender 4.5 LTS，保留相对链接、集合名称、原点和单位。模型来自公开版。请勿把内部工程直接另存到仓库，保存前检查文件浏览器记录、外链、已打包数据、文本块、标签和自定义属性。截图与 Issue 同样公开。

```bash
blender -b --factory-startup --disable-autoexec --python-exit-code 1 blender/master.blend --python scripts/check_scene.py
git status --short --branch
git add -- docs/film/framing.md
git diff --cached --name-status
git diff --cached --check
bash scripts/check-staged.sh
```

- 预期看到三行 `PASS`。检查覆盖相对依赖、两层互斥、设备落地与桌面支承、主要设备的静态包围盒。它无法判断美术质量或现场可行性。仍须重开、切层、对照同机位预览。
- 暂存检查只核对文件大小和部分路径。超过 50 MiB 时优先精简或拆分，超过 100 MiB 时检查会失败。不要强制添加忽略文件。文档改动可只做链接和暂存检查。
- 只暂存本次认领的路径。试验预览附在 PR，保留原渲染于本地。两人都在推进任务时，负责人统一维护 [STATUS](../STATUS.md)，减少同时编辑。模型基线发生变化时一并复核索引和首页预览。

## 4　提交 PR

```bash
git commit -m "记录绘生区域的三个构图和转场依据"
git push -u origin visual/framing
```

在 GitHub 以 `LiShopping/DCS-lab:main` 为目标创建 PR。填写[审阅模板](../.github/pull_request_template.md)，用 `Refs #3` 关联原任务，附验证提交和预览。由另一位成员在干净副本复核，再由负责人合入。不要直接向主线推送日常任务。此处描述团队流程，未要求平台强制审批。

若两人同时修改了同一 `.blend`，先分别保留两个分支的文件。由文件负责人用 Blender 比较并整合所需集合，重新验证后更新 PR。不要文本合并或直接覆盖另一份文件。

## 5　交接和释放

暂停时把下面一段贴到原 Issue 或 PR，方便下一位直接复现。合并后记录主线提交、更新状态，关闭任务并释放文件。未合并时明确是否继续占用。开始下一项任务前，先核对上游任务的验收结论与已合入的文件，不能仅凭 Issue 编号判断已经完成。

```text
任务与负责人
分支 / PR / 已验证的提交
改过的文件与仍占用的文件
从哪个工程、视图层、机位看，预期有什么变化
已通过的检查、预览和已知限制
待确认的决定、接手角色和第一步
```
