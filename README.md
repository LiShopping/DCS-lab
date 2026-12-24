# DCS lab

用于干湿闭环实验室项目汇报的 Blender 场景。当前可以切换规划与空架两种视图，调整设备外观、摆位和镜头。

[两人任务表](STATUS.md#两人任务表) · [Agent 接手指南](AGENTS.md) · [模型索引](blender/README.md) · [协作与 PR](docs/collaboration.md)

**当前任务**　[#1 复现工程](https://github.com/LiShopping/DCS-lab/issues/1) 已通过。协作者先按修改后的计划整理 [#2 设备排布](https://github.com/LiShopping/DCS-lab/issues/2)，在 Issue 中发图和简短说明。负责人确认排布后再启动 [#3 汇报叙事](https://github.com/LiShopping/DCS-lab/issues/3)。构图、分镜和渲染以后再讨论。

协作者可把下面这段发给自己的 Agent。

> 我是 DCS lab 的协作者。请先读 AGENTS.md、STATUS.md 和 https://github.com/LiShopping/DCS-lab/issues/2 的正文及最新留言。用 v06 作对照，根据修改后的计划整理整体排布。若最新计划不完整，请先列出影响摆位的疑问。只在本地副本试摆，给我一张可公开的俯视图或标注草图和简短的变化说明。保留原工程，先不发评论或推送。

![v06 规划展示。蓝垫双门在左下，绘生平台在左前，白柱居中，T20 在右前。](docs/overview.jpg)

*公开版 v06 · 规划视图。场景使用示意尺寸。模型用于视觉评审，不能据此判断实际安装条件或建设进度。*

## 第一次打开

使用 Blender 4.5 LTS 和普通 Git。无需 Git LFS、MCP 或第三方插件。

```bash
git clone https://github.com/LiShopping/DCS-lab.git
cd DCS-lab
blender -b --factory-startup --disable-autoexec --python-exit-code 1 blender/master.blend --python scripts/onboard.py
```

已有副本时直接在仓库根目录运行最后一行。命令中的 `blender` 可替换为本机可执行文件。入门检查会加载总装和 13 份相对依赖，生成两张同机位预览。看到三行 `PASS` 和一行 `READY` 后，到终端提示的 `renders/onboarding-*/` 查看 `01-plan.png` 与 `02-rack.png`。每次运行都创建新目录，模型保持原样。

用 Blender 的「文件 → 打开」选择 `blender/master.blend` 即可查看和编辑。请保留仓库目录结构。只想看模型也可下载并完整解压仓库 ZIP。

1. 在窗口右上角切换视图层。**01 · 规划展示** 显示绘生主平台，**02 · 空架对照** 显示相同位置的预留架。
2. 按小键盘 `7` 看俯视，按 `0` 看相机。没有小键盘时，在「视图」菜单中选择视点或相机。按 `F12` 查看渲染。
3. 改位置时在总装的大纲视图中选择设备根对象。改外形时打开[对应分件](blender/README.md)，保留集合名和原点。重开总装即可检查更新。

## 开始参与

接受仓库邀请的成员可在本仓库推送任务分支，并向 `main` 发起 PR。先在[开放任务](https://github.com/LiShopping/DCS-lab/issues)确认谁在做什么。同一时间每个 `.blend` 只交给一位编辑者。两人互审，由负责人合入。首次只读复现只需在 Issue 回报。

平时只检查模型、无需生成图片时，从仓库根目录运行以下命令。

```bash
blender -b --factory-startup --disable-autoexec --python-exit-code 1 blender/master.blend --python scripts/check_scene.py
```

检查通过时会分别输出文件依赖和两个视图层的 `PASS`。检查范围和交接范例见[协作指南](docs/collaboration.md)。

本仓库只收录可公开的视觉工程、预览和说明。现场照片、测量数据、原始演示材料及内部工程请保留在授权环境。设备外观为项目示意，商标归各自权利人所有。
