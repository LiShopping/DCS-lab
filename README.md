# DCS lab

用于干湿闭环实验室项目汇报的 Blender 场景。当前可以切换规划与空架两种视图，调整设备外观、摆位和镜头。

[当前进度与下一步](STATUS.md) · [模型索引](blender/README.md) · [认领任务和提交 PR](docs/collaboration.md)

![v06 规划展示。蓝垫双门在左下，绘生平台在左前，白柱居中，T20 在右前。](docs/overview.jpg)

*公开版 v06 · 规划视图。场景使用示意尺寸。模型用于视觉评审，不能据此判断实际安装条件或建设进度。*

## 第一次打开

使用 Blender 4.5 LTS 和普通 Git。无需 Git LFS、MCP 或第三方插件。

```bash
git clone https://github.com/LiShopping/DCS-lab.git
cd DCS-lab
blender blender/master.blend
```

也可以在 Blender 的「文件 → 打开」中选择 `blender/master.blend`。请保留整个仓库的目录结构，总装通过相对路径引用其余 13 个工程文件。若只想看模型，可下载并完整解压仓库 ZIP。

1. 在窗口右上角切换视图层。**01 · 规划展示** 显示绘生主平台，**02 · 空架对照** 显示相同位置的预留架。
2. 按小键盘 `7` 看俯视，按 `0` 看相机。没有小键盘时，在「视图」菜单中选择视点或相机。按 `F12` 查看渲染。
3. 改位置时在总装的大纲视图中选择设备根对象。改外形时打开[对应分件](blender/README.md)，保留集合名和原点。重开总装即可检查更新。

## 开始参与

先看 [STATUS](STATUS.md)，再在 Issue 写明自己要改的文件。同一时间每个 `.blend` 只交给一位编辑者。用独立分支提交 PR，附同机位预览、检查结果和交接说明。有写入权限的成员可直接推分支，其他协作者从 Fork 发起 PR。

从仓库根目录运行以下只读检查。命令中的 `blender` 可替换为本机 Blender 可执行文件的路径。

```bash
blender -b --factory-startup --disable-autoexec --python-exit-code 1 blender/master.blend --python scripts/check_scene.py
```

检查通过时会分别输出文件依赖和两个视图层的 `PASS`。检查范围和交接范例见[协作指南](docs/collaboration.md)。

本仓库只收录可公开的视觉工程、预览和说明。现场照片、测量数据、原始演示材料及内部工程请保留在授权环境。设备外观为项目示意，商标归各自权利人所有。
