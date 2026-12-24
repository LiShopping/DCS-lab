# E16 轮式双臂机器人

[播放或下载 12 秒无声视频](E16-panels.mp4) · [打开动画工程](../../blender/E16-panels.blend) · [打开独立机器人](../../blender/standalone/E16.blend)

用 Blender 4.5 LTS 打开动画工程，鼠标移到 3D 视图并按空格播放。按小键盘 0 回到相机。画面每 4 秒切换一次工位。想看指尖时，在时间线输入下表中的特写帧。渲染视图可查看胸前标识与光效。

| 设备 | 帧范围 | 指尖特写 | 全景与局部 |
| --- | --- | --- | --- |
| [96XL 侧挂屏](../../blender/standalone/E01_96XL.blend) | 1–96 | 第 61 帧，左手 | [全景](E01-wide.jpg) · [特写](E01-hover.jpg) |
| [绘生主平台](../../blender/equipment/E02A.blend) | 97–192 | 第 157 帧，右手 | [全景](E02A-wide.jpg) · [特写](E02A-hover.jpg) |
| [细胞冻存柜](../../blender/equipment/E05.blend) | 193–288 | 第 253 帧，左手 | [全景](E05-wide.jpg) · [特写](E05-hover.jpg) |

![绘生主平台的指尖对位特写](E02A-hover.jpg)

[机器人正面](hero.jpg) · [头部和手部细节](detail.jpg) · [背面](back.jpg)

## 调整动画

- 在副本中搜索 `MOVE STATION`，选择对应设备的父对象。按 G 后按 Shift+Z 在平面移动，或按 R、Z 转向。该段的机器人、设备、目标、机位和灯光会一起跟随。
- 只改屏幕位置或朝向时，需手动调整 `SURFACE` 和关节关键帧，再检查 `INDEX TIP` 与 `HOVER` 的对位。单独拖动目标不会自动求解手臂。
- 机器人单机的集合是 `E16_MOBILE`。选择 `E16 | ROOT · floor` 移动整机。腰部、头部、双臂和各指节可单独调整。动画里使用已追加的可编辑副本，单机改动需要另行同步。三台设备由相对路径链接，请保留文件夹结构。

三段展示靠近、指向、亮起光圈和收手。特写帧中指尖定位点距屏面约 5 毫米。光圈与切换均由关键帧控制。演示不含真实触控、自主导航、视觉分析或服务器控制。机器人未放入玻璃房主场景。标识归相应权利人所有。

## 复核与打包

在仓库根目录运行以下命令。检查会读取单机、内嵌贴图、设备链接、三段相机和特写帧的指尖距离。通过时输出四行 `PASS`，不会保存工程。

```bash
blender -b --factory-startup --disable-autoexec --python-exit-code 1 --python scripts/check_e16.py
```

可[下载完整 main](https://github.com/LiShopping/DCS-lab/archive/refs/heads/main.zip)，也可从含 E16 的提交单独导出机器人套件。在仓库根目录运行以下命令，解压后从 `docs/E16/README.md` 开始。

```bash
git archive -o ../DCS_E16.zip --prefix=DCS_E16/ HEAD blender/E16-panels.blend blender/standalone/E16.blend blender/standalone/E01_96XL.blend blender/equipment/E02A.blend blender/equipment/E05.blend docs/E16 scripts/check_e16.py
```
