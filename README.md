# DCS Lab · 干湿闭环实验室

**[最新发布 · DCS Lab 1.0](https://github.com/LiShopping/DCS-lab/releases/tag/project/v1.0)**　·　[下载工程包（42.4 MiB）](https://github.com/LiShopping/DCS-lab/releases/download/project/v1.0/DCS-Lab-1.0.zip)　·　[SHA-256 校验](https://github.com/LiShopping/DCS-lab/releases/download/project/v1.0/SHA256SUMS.txt)　·　[观看 12 秒机器人动画](docs/E16/E16-panels.mp4)

从西廊看进玻璃房，沿着展台走到南廊，对照设备摆位与参观视线。项目提供两套可编辑的 Blender 场景、E16 机器人动画、35 幕交互汇报资料和 C05 连续影片制作代码。

[![第 22 版规划。西廊正对中柱三面屏，左侧是测序展台，右侧是 YellowR 16 和绘生主平台。](docs/issue-2-v22/west.jpg)](docs/issue-2-v22/west.jpg)

*第 22 版规划 · 西廊视角*　[全室俯视](docs/issue-2-v22/top.jpg) · [规划说明与相机路线](docs/issue-2-v22/README.md)

| 西南转角 · 透过玻璃看绘生主平台 | 南廊 · 回看 96XL 和存储区 |
| :---: | :---: |
| [![西南转角的玻璃外墙和绘生主平台](docs/issue-2-v22/corner.jpg)](docs/issue-2-v22/corner.jpg) | [![南廊视角下的 96XL、液氮罐和存储柜](docs/issue-2-v22/south.jpg)](docs/issue-2-v22/south.jpg) |

<details>
<summary>展开全室俯视图、东侧设备和 96XL 两侧特写</summary>

**全室俯视**　入口朝下，上南下北，左东右西。

[![第 22 版规划俯视图，入口在下方，西廊在右侧](docs/issue-2-v22/top.jpg)](docs/issue-2-v22/top.jpg)

| 东侧 · 合成仪、T7 与风淋间 | 风淋间南侧 · 安全柜与灭火器箱 |
| :---: | :---: |
| [![东侧设备排列及 T7 朝向](docs/issue-2-v22/east.jpg)](docs/issue-2-v22/east.jpg) | [![风淋间旁的安全柜与红色灭火器箱](docs/issue-2-v22/safety.jpg)](docs/issue-2-v22/safety.jpg) |
| **96XL · 侧屏与支臂** | **96XL · 另一侧外伸件** |
| [![96XL 的侧屏、支臂和相邻液氮罐](docs/issue-2-v22/xl.jpg)](docs/issue-2-v22/xl.jpg) | [![从绘生主平台一侧查看 96XL 的外伸件](docs/issue-2-v22/side.jpg)](docs/issue-2-v22/side.jpg) |

</details>

## 打开工程

完整解压 [DCS-Lab-1.0.zip](https://github.com/LiShopping/DCS-lab/releases/download/project/v1.0/DCS-Lab-1.0.zip)，先读 `START-HERE.txt`。用 **Blender 4.5 LTS** 打开下表中的工程，保留 `blender/` 和 `docs/` 的相对位置。浏览模型无需额外插件或 Git LFS。

| 想看什么 | 打开哪个文件 | 怎么看 |
| --- | --- | --- |
| T7 与双桌试摆 | [`blender/master.blend`](blender/master.blend) | T7 位于原空架位置，正面朝向 T20。保留右侧双桌和柱旁小台，已移除桌端推车。 |
| 第 22 版规划 | [`docs/issue-2-v22/layout.blend`](docs/issue-2-v22/layout.blend) | 切到默认相机 `walk`，沿 648 帧路线从西廊走到南廊。 |
| E16 面板动画 | [`blender/E16-panels.blend`](blender/E16-panels.blend) | 从第 1 帧按空格播放，每 4 秒切换一个工位。 |

小键盘 `7` 看俯视，`0` 切到相机，`F12` 渲染当前帧。没有小键盘时，可在「视图」菜单选择视点。

两套布局分别保存。第 22 版规划仍待[项目负责人确认](https://github.com/LiShopping/DCS-lab/issues/2)。摆位、参观路线和设备联动均为示意，现场安装与运行情况待核实。

<details>
<summary>主场景分件、独立设备与旧版对照</summary>

主场景引用 14 份分件。视图层为「01 · T7 试摆」，T7 在集合 32，绘生主平台与空架分别保留在隐藏集合 30、31。调整摆位时选中总装内的设备根对象，调整外形时打开[对应分件](blender/README.md)。

五份[独立设备](blender/README.md#独立设备)可分别打开，主场景不加载它们。

[96XL](blender/standalone/E01_96XL.blend) · [绘生配药工作站](blender/standalone/E02B_Huisheng.blend) · [G99](blender/standalone/E14_G99.blend) · [E25](blender/standalone/E15_E25.blend) · [E16](blender/standalone/E16.blend)

下图为[房间试摆标签 `room/v1.0`](https://github.com/LiShopping/DCS-lab/tree/room/v1.0) 的试摆预览，保留了后来由 [#8](https://github.com/LiShopping/DCS-lab/pull/8) 移除的桌端推车。更早的[现场复核版](https://github.com/LiShopping/DCS-lab/tree/4620fea83dc314666d26d5699717d619572df613)可用于对照空架位置。

![原房间试摆预览，入口在左下，左前为 T7，右侧为双桌](docs/overview.jpg)

</details>

## E16 轮式双臂机器人

[观看 12 秒无声短片](docs/E16/E16-panels.mp4) · [查看全景、特写和动画编辑说明](docs/E16/README.md)

| 96XL 侧挂屏 | 绘生主平台 | 细胞冻存柜 |
| :---: | :---: | :---: |
| [![E16 靠近 96XL 侧屏](docs/E16/E01-wide.jpg)](docs/E16/E01-wide.jpg) | [![E16 右手指尖对准绘生主平台面板](docs/E16/E02A-hover.jpg)](docs/E16/E02A-hover.jpg) | [![E16 在细胞冻存柜前抬起左臂](docs/E16/E05-wide.jpg)](docs/E16/E05-wide.jpg) |

可在第 61、157、253 帧查看指尖特写。手臂动作与面板光圈由关键帧控制，实际触控与自主调度能力尚未验证。

## 35 幕汇报与影片

- **[交互汇报 1.0](docs/film/report-v1.0/README.md)** 由讲者控制节奏。[逐幕讲解与转场](docs/film/report-v1.0/stops.md)列出 11 个实验室停点，播放内容沿用 [v19 的版本清单与恢复工具](docs/film/scroll-v19/README.md)。
- **[C05 连续影片](docs/film/cinematic-c05/README.md)** 使用独立时间线。制作代码和[剪辑清单](docs/film/cinematic-c05/version.json)记录七处镜头修订，全片 14,953 帧，约 5 分 12 秒。

公开包内可直接播放 E16 短片。完整交互 HTML、C05 成片和重建所需的授权素材未随包分发。

## 检查与预览

<details>
<summary>生成主场景全景与俯视图</summary>

从项目根目录运行，必要时将 `blender` 换成本机 Blender 可执行文件的路径。

```bash
blender -b --factory-startup --disable-autoexec --python-exit-code 1 blender/master.blend --python scripts/onboard.py
```

看到三行 `PASS`、两行 `PREVIEW` 和一行 `READY` 后，在输出的 `renders/onboarding-*/` 目录查看 `01-overview.png` 和 `02-top.png`。只检查工程时，把命令末尾的脚本换成 `scripts/check_scene.py`。

</details>

<details>
<summary>检查汇报停点和影片剪辑</summary>

在项目根目录用 Python 3.11 或更高版本运行，无需媒体素材。

```bash
python3 docs/film/report-v1.0/verify.py
python3 docs/film/cinematic-c05/assemble.py check
python3 docs/film/cinematic-c05/test_cut.py
```

</details>

## 开始参与

[项目状态](STATUS.md) · [协作与 PR](docs/collaboration.md) · [Agent 接手指南](AGENTS.md) · [全部发布版本](https://github.com/LiShopping/DCS-lab/releases)

```bash
git clone --depth 1 --no-tags https://github.com/LiShopping/DCS-lab.git
cd DCS-lab
```

已有副本先用 `git status --short --branch` 核对分支与改动。在干净的 `main` 上执行 `git pull --ff-only origin main`，再用 Blender 重新打开工程。每份工程同一时间由一人编辑。布局确认后，再按[汇报叙事 #3](https://github.com/LiShopping/DCS-lab/issues/3)推进正式叙事。

<details>
<summary>交给 Agent 的首次复现说明</summary>

> 请先读 AGENTS.md 和 STATUS.md。在 main 上只读打开 blender/master.blend，核对 T7、白柱、T20 和双桌，确认空架与绘生主平台已隐藏。报告所用提交、检查结果和未验证项。保留本地改动，不发表评论或推送。

</details>

项目整合版使用 `project/v1.0`，房间试摆与交互汇报分别使用 [`room/v1.0`](https://github.com/LiShopping/DCS-lab/tree/room/v1.0) 和 [`report/v1.0`](https://github.com/LiShopping/DCS-lab/tree/report/v1.0)。仓库只收录可公开的工程、预览与说明。设备外观为项目示意，商标归各自权利人所有。
