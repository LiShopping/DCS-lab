# DCS lab · v1.0 玻璃房 T7 试摆

用于干湿闭环实验室项目汇报的 Blender 工程。用 Blender 4.5 LTS 打开 [blender/master.blend](blender/master.blend) 即可查看方案。请完整下载仓库，保留主场景和 14 份相对链接的分件。

[项目状态](STATUS.md) · [Agent 接手指南](AGENTS.md) · [模型索引](blender/README.md) · [协作与 PR](docs/collaboration.md)

![v1.0 试摆。入口位于左下，T7 在原空架处，T20 在右前，右侧保留双桌。](docs/overview.jpg)

**本版变动**　左前方的绘生空架已隐藏，同一位置改放一台 DNBSEQ-T7，正面朝向 T20。其余设备沿用[现场复核版](https://github.com/LiShopping/DCS-lab/tree/4620fea83dc314666d26d5699717d619572df613)的摆位。T7 为规划示意，现场安装情况尚未确认。图中尺寸只供视觉评审。

## 打开工程

使用普通 Git，无需 Git LFS、MCP 或第三方插件。也可[下载含独立设备的完整工程](https://github.com/LiShopping/DCS-lab/archive/refs/heads/main.zip)并完整解压。

**E16 轮式双臂机器人**　[12 秒视频](docs/E16/E16-panels.mp4) · [全景、指尖特写与操作说明](docs/E16/README.md) · [可编辑动画](blender/E16-panels.blend)。从第 1 帧按空格播放，依次查看 96XL、绘生主平台和细胞冻存柜。三段均为预设动画，玻璃房布局保持不变。

**未摆入玻璃房的设备**　[96XL](blender/standalone/E01_96XL.blend)、[绘生配药工作站](blender/standalone/E02B_Huisheng.blend)、[G99](blender/standalone/E14_G99.blend)、[E25](blender/standalone/E15_E25.blend)、[E16](blender/standalone/E16.blend) 可分别打开。[模型索引](blender/README.md#独立设备)列出了集合和可调部件。请下载 main 获取全部补充工程，[原 v1.0 标签](https://github.com/LiShopping/DCS-lab/tree/v1.0) 保留补充前的主场景和分件。

```bash
git clone --depth 1 --no-tags https://github.com/LiShopping/DCS-lab.git
cd DCS-lab
```

已有副本请先用 `git status --short --branch` 核对分支与改动。在干净的 `main` 上执行 `git pull --ff-only origin main`。切换版本后，在 Blender 中重新打开工程。

- 主场景只有 **01 · T7 试摆** 视图层。T7 在集合 32，绘生主平台与空架分别保留在隐藏集合 30、31。
- 小键盘 `7` 看俯视，`0` 看相机，`F12` 渲染。俯视入口朝下，上南下北。没有小键盘时可在「视图」菜单选择视点。
- 调整摆位选总装内的设备根对象，修改外形请打开[对应分件](blender/README.md)。同一时间每份工程由一人编辑。

## 检查与预览

从仓库根目录运行。可将 `blender` 替换成本机 Blender 可执行文件。

```bash
blender -b --factory-startup --disable-autoexec --python-exit-code 1 blender/master.blend --python scripts/onboard.py
```

脚本检查工程并从同一方案生成全景 `01-overview.png` 和俯视图 `02-top.png`。看到三行 `PASS`、两行 `PREVIEW` 和一行 `READY` 后，在终端提示的 `renders/onboarding-*/` 查看。每次创建新目录，源文件保持不变。

只需检查时，可跳过出图。

```bash
blender -b --factory-startup --disable-autoexec --python-exit-code 1 blender/master.blend --python scripts/check_scene.py
```

## 开始参与

[后续布局 #2](https://github.com/LiShopping/DCS-lab/issues/2) 保持开放。T7 的摆位供讨论，整体方案仍待负责人确认。确认后再开始 [#3 汇报叙事](https://github.com/LiShopping/DCS-lab/issues/3)。

协作者可将下面的说明交给自己的 Agent。

> 请读 AGENTS.md 和 STATUS.md，使用 main 的 v1.0 主场景做只读复现，核对 T7、白柱、T20 和桌区，确认绘生空架已隐藏。告诉我验证的提交和检查结果。先不修改工程、发表评论或推送。

同仓库成员在任务分支工作，按[协作指南](docs/collaboration.md)提交 PR。仓库只收录可公开的视觉工程、预览和说明。现场照片、测量数据、原始演示材料及内部工程保留在授权环境。设备外观为项目示意，商标归各自权利人所有。
