# 从认领到交接

[工程入口](../README.md) · [当前状态](../STATUS.md) · [模型索引](../blender/README.md) · [认领任务](https://github.com/LiShopping/DCS-lab/issues/new/choose)

## 1　先认领文件

在 Issue 写清目标、负责人、基准提交、准备编辑的文件和验收机位。检索开放的 Issue 和 PR，确认同一路径无人占用。**一个二进制文件同一时间只交给一位编辑者。** 这是团队约定，普通 Git 不自动锁文件。

例如，改 T20 机械臂只认领 `blender/equipment/T20/parts/arm.blend`。若还要移动整机，另请布局负责人处理 `blender/master.blend`。其他人可以同时改不同分件。

## 2　克隆并开短分支

有写入权限时直接克隆。没有写入权限时先在 GitHub Fork，再将下面克隆地址替换为自己的 Fork。

```bash
git clone https://github.com/LiShopping/DCS-lab.git
cd DCS-lab
git switch -c model/arm-finish
```

已有工作副本时，先在干净的工作区同步最新主线。有写入权限的成员使用 `git fetch origin` 后从 `origin/main` 新建分支。Fork 用户首次执行 `git remote add upstream https://github.com/LiShopping/DCS-lab.git`，随后 `git fetch upstream` 并从 `upstream/main` 新建分支。如果在 Orca 中工作，沿用团队独立工作区的分支交接方式。

## 3　编辑和复核

使用 Blender 4.5 LTS，保留相对链接、集合名称、原点和单位。模型来自公开版。请勿把内部工程直接另存到仓库，保存前检查文件浏览器记录、外链、已打包数据、文本块、标签和自定义属性。截图与 Issue 同样公开。

```bash
blender -b --factory-startup --disable-autoexec --python-exit-code 1 blender/master.blend --python scripts/check_scene.py
git status --short --branch
git add -- blender/equipment/T20/parts/arm.blend
git diff --cached --name-status
bash scripts/check-staged.sh
```

- 预期看到三行 `PASS`。检查覆盖相对依赖、两层互斥、设备落地与桌面支承、主要设备的静态包围盒。它无法判断美术质量或现场可行性。仍须重开、切层、对照同机位预览。
- 暂存检查只核对文件大小和部分路径。超过 50 MiB 时优先精简或拆分，超过 100 MiB 时检查会失败。不要强制添加忽略文件。文档改动可只做链接和暂存检查。
- 改了展示内容时，在同一 PR 更新 [STATUS](../STATUS.md)、索引和必要的公开预览。只暂存本次改动的路径。

## 4　提交 PR

```bash
git commit -m "调整机械臂外观材质"
git push -u origin model/arm-finish
```

在 GitHub 以 `LiShopping/DCS-lab:main` 为目标创建 PR。填写[审阅模板](../.github/pull_request_template.md)，附验证提交和同机位前后图。由另一位成员在干净副本复核，再由维护者合入。此处描述团队流程，未要求平台强制审批。

若两人同时修改了同一 `.blend`，先分别保留两个分支的文件。由文件负责人用 Blender 比较并整合所需集合，重新验证后更新 PR。不要文本合并或直接覆盖另一份文件。

## 5　交接和释放

暂停时把下面一段贴到原 Issue 或 PR，方便下一位直接复现。合并后记录主线提交、更新状态，关闭任务并释放文件。未合并时明确是否继续占用。

```text
任务与负责人
分支 / PR / 已验证的提交
改过的文件与仍占用的文件
从哪个工程、视图层、机位看，预期有什么变化
已通过的检查、预览和已知限制
待确认的决定、接手角色和第一步
```
