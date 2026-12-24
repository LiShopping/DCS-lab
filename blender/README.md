# Blender 工程索引

入口为 [master.blend](master.blend)，仅有 `01 · T7 试摆` 视图层。米制，Z 轴向上。俯视时入口在下，右方为 +X，远端为 +Y。比例用于构图。移动设备时选带编号的根对象。保留父子关系与集合实例。

| 要修改的内容 | 打开的文件 | 总装中查看 |
| --- | --- | --- |
| 机位、灯光、摆位、空架、边柜、展桌、白柱和小家具 | [master.blend](master.blend) | 31 为隐藏的空架，40 为白柱，41 为小台与推车，90 为相机与灯光 |
| 玻璃、地面、门、蓝色地垫、消洗间 | [architecture/site.blend](architecture/site.blend) | 00 建筑链接。建筑自带的旧柱占位保持隐藏 |
| T20 整组 | [equipment/T20/T20.blend](equipment/T20/T20.blend) | 10 集合中的 E06，分件见下方 |
| T7 单机 | [E13](equipment/E13.blend) | 32 集合中的 E13，链接集合 `E13_DNBSEQ_T7`。整机在原空架位，正面朝向 T20 |
| 绘生主平台 | [E02A](equipment/E02A.blend) | 30 集合仅保留规划资产引用，已从试摆视图与渲染排除 |
| 后排 | [E03 双窗主柜](equipment/E03.blend) · [E04 罐体](equipment/E04.blend) · [E05 冻存柜](equipment/E05.blend) | 11 集合，移动主柜或冻存柜时注意关联对象 |
| 桌面设备 | [E09](equipment/E09.blend) · [E10](equipment/E10.blend) · [E11](equipment/E11.blend) · [E12](equipment/E12.blend) | 20 集合，四件设备随 BENCH 移动 |

T20 的 [机械臂](equipment/T20/parts/arm.blend)、[柜体](equipment/T20/parts/cabinets.blend) 与[光学柜](equipment/T20/parts/optics.blend) 分库存放。若只修改局部外观，仅提交该分件即可。总装通过 T20 工程间接加载三者。

## 独立设备

这五份工程独立存放在 `standalone/`，主场景不加载它们。直接打开文件即可编辑。试摆时先保存场景副本，再用「文件 → 链接 → Collection」选择下表的顶层集合，启用相对路径，移动本地集合实例。各机正面朝 −Y，+Z 向上，原点在底部。

| 模型 | 顶层集合 | 可调整的部分 |
| --- | --- | --- |
| [96XL](standalone/E01_96XL.blend) | `E01_96XL_PROXY` | 主机、底柜、挂屏和顶罩独立分组。按展示比例制作，留意右侧托盘外伸 |
| [绘生配药工作站](standalone/E02B_Huisheng.blend) | `E02B_HUISHENG_STATION` | 八组可单独移动，同类网格共享。规划外观，未配桌架 |
| [DNBSEQ-G99](standalone/E14_G99.blend) | `E14_DNBSEQ_G99` | 闭合外观，屏幕与灯带分别用 LCD、Wave 材质 |
| [DNBSEQ-E25](standalone/E15_E25.blend) | `E15_DNBSEQ_E25` | 计算模块和主机可分开。选 `E15 \| 03 Display hinge X` 调局部 X 旋转，0° 收屏，默认 44° |
| [E16 轮式双臂机器人](standalone/E16.blend) | `E16_MOBILE` | 可调底盘、腰、头部、左右臂和手指。胸前展示贴图已内嵌 |

绘生主平台 E02A 与配药工作站 E02B 分开建模。E02A 已作为隐藏分件随主场景分发。以上设备仅用于外观与构图评审。

## E16 面板动画

[E16-panels.blend](E16-panels.blend) 使用单独追加的机器人和相对链接的 96XL、E02A、E05。机器人单机修改不会自动同步到动画。按[演示说明](../docs/E16/README.md)查看三段动作、调整工位和核对依赖。

## 保存前

- 保留唯一的试摆视图层。集合 32 中的 T7 可见，30 和 31 保持隐藏。白柱使用总装中的 P。T7 外观参考厂商资料，正面轴向按三列面板推定，侧背和轮脚为示意。
- 保留库文件、根集合和相对路径。设备原点一般位于底面中心，设备组与机械臂沿用其现有基准。
- 新加外观资产时同步调整[检查脚本](../scripts/check_scene.py)和索引。玻璃房主场景及分件不使用外部或内嵌图片。E16 的两份独立工程仅内嵌胸前展示贴图。
- 保存后在独立进程重开，按[协作指南](../docs/collaboration.md)检查试摆全景和俯视图。
