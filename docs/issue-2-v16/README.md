# EZY LAB 第 16 版 · 西廊与南侧参观

关联 #2，供负责人复核。完整检出本分支后，用 Blender 4.5 打开 [layout.blend](layout.blend)。所用公开分件在仓库内以相对路径引用。原有 1.0 主场景和设备库保持不变。

![俯视图，入口朝下，上南下北，左东右西](top.jpg)

## 布局

- 西侧从北向南依次是 T20、双排测序展台、单桌与绘生。保留时空一体机和 C4 示意，绘生柜门朝西。
- 中柱北、西、南三面设屏。物料堆站放在柱东侧，取放口朝东。96XL 放在消洗间南侧，面朝西。
- 样本存储柜与液氮罐沿用 1.0 摆位。YellowR 16 置于原合成仪区域，面板朝南，承台向北退让。合成仪和边柜位于东侧。

| 西侧正看 · west | 西南转角 · corner |
| --- | --- |
| ![西侧主视线](west.jpg) | ![西南转角](corner.jpg) |
| 绕过展柱 · south | 南侧正看 · yellow |
| ![绕柱后](south.jpg) | ![YellowR 16 正面](yellow.jpg) |

请复核柱后堆站在西廊的遮挡效果，以及南廊能否作为 YellowR 16 的主要观看点。外廊、展柱、设备与家具均采用公开示意比例，柜门按关闭状态展示。操作、检修及通行净距待现场复核。

从仓库根目录检查相对引用、朝向、支承与主要设备的外包框。

~~~sh
blender -b --factory-startup --disable-autoexec docs/issue-2-v16/layout.blend --python-exit-code 1 -P docs/issue-2-v16/check.py
~~~
