# DCS lab · v1 现场布局

用于干湿闭环实验室项目汇报的 Blender 工程。用 Blender 4.5 LTS 打开 [blender/master.blend](blender/master.blend) 即可查看当前现场。请完整下载仓库，保留 13 个相对链接指向的分件。

[项目状态](STATUS.md) · [Agent 接手指南](AGENTS.md) · [模型索引](blender/README.md) · [协作与 PR](docs/collaboration.md)

![v1 现场布局。入口位于左下，预留空架在左前，T20 在右前，右侧保留双桌。](docs/overview.jpg)

*现场复核确定了设备相对摆位。图中标尺和设备外廓采用公开示意比例，仅用于视觉评审。*

## 打开工程

使用普通 Git，无需 Git LFS、MCP 或第三方插件。也可[下载 main](https://github.com/LiShopping/DCS-lab/archive/refs/heads/main.zip)并完整解压。

```bash
git clone --depth 1 --no-tags https://github.com/LiShopping/DCS-lab.git
cd DCS-lab
```

已有副本请先用 `git status --short --branch` 核对分支与改动。在干净的 `main` 上执行 `git pull --ff-only origin main`。切换版本后，在 Blender 中重新打开工程。

- 主场景只有 **01 · 现场现状**。绘生位置保留空架，右侧保留双桌。规划整机未布置。
- 小键盘 `7` 看俯视，`0` 看相机，`F12` 渲染。俯视入口朝下，上南下北。没有小键盘时可在「视图」菜单选择视点。
- 调整摆位选总装内的设备根对象，修改外形请打开[对应分件](blender/README.md)。同一时间每份工程由一人编辑。

## 检查与预览

从仓库根目录运行。可将 `blender` 替换成本机 Blender 可执行文件。

```bash
blender -b --factory-startup --disable-autoexec --python-exit-code 1 blender/master.blend --python scripts/onboard.py
```

脚本检查工程并从同一现场生成全景 `01-overview.png` 和俯视图 `02-top.png`。看到三行 `PASS`、两行 `PREVIEW` 和一行 `READY` 后，在终端提示的 `renders/onboarding-*/` 查看。每次创建新目录，源文件保持不变。

只需检查时，可跳过出图。

```bash
blender -b --factory-startup --disable-autoexec --python-exit-code 1 blender/master.blend --python scripts/check_scene.py
```

## 开始参与

[后续布局 #2](https://github.com/LiShopping/DCS-lab/issues/2) 保持开放，尚未安排。v1 用于记录当前现场。等待负责人确认后续方案后，再开始 [#3 汇报叙事](https://github.com/LiShopping/DCS-lab/issues/3)。

协作者可将下面的说明交给自己的 Agent。

> 请读 AGENTS.md 和 STATUS.md，使用 main 的 v1 主场景做只读复现，核对空架、白柱、T20 和桌区。告诉我验证的提交和检查结果。先不修改工程、发表评论或推送。

同仓库成员在任务分支工作，按[协作指南](docs/collaboration.md)提交 PR。仓库只收录可公开的视觉工程、预览和说明。现场照片、测量数据、原始演示材料及内部工程保留在授权环境。设备外观为项目示意，商标归各自权利人所有。
