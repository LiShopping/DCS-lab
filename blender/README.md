# Blender 工程索引

入口为 [master.blend](master.blend)，仅有 `01 · 现场现状` 视图层。米制，Z 轴向上。俯视时入口在下，右方为 +X，远端为 +Y。比例用于构图。移动设备时选带编号的根对象。保留父子关系与集合实例。

| 要修改的内容 | 打开的文件 | 总装中查看 |
| --- | --- | --- |
| 机位、灯光、摆位、空架、边柜、展桌、白柱和小家具 | [master.blend](master.blend) | 31 为空架，40 为白柱，41 为小台与推车，90 为相机与灯光 |
| 玻璃、地面、门、蓝色地垫、消洗间 | [architecture/site.blend](architecture/site.blend) | 00 建筑链接。建筑自带的旧柱占位保持隐藏 |
| T20 整组 | [equipment/T20/T20.blend](equipment/T20/T20.blend) | 10 集合中的 E06，分件见下方 |
| 绘生主平台 | [E02A](equipment/E02A.blend) | 30 集合仅保留规划资产引用，已从现场视图与渲染排除 |
| 后排 | [E03 双窗主柜](equipment/E03.blend) · [E04 罐体](equipment/E04.blend) · [E05 冻存柜](equipment/E05.blend) | 11 集合，移动主柜或冻存柜时注意关联对象 |
| 桌面设备 | [E09](equipment/E09.blend) · [E10](equipment/E10.blend) · [E11](equipment/E11.blend) · [E12](equipment/E12.blend) | 20 集合，四件设备随 BENCH 移动 |

T20 的 [机械臂](equipment/T20/parts/arm.blend)、[柜体](equipment/T20/parts/cabinets.blend) 与[光学柜](equipment/T20/parts/optics.blend) 分库存放。若只修改局部外观，仅提交该分件即可。总装通过 T20 工程间接加载三者。

## 保存前

- 保留唯一的现场视图层和空架。白柱使用总装中的 P。规划资产维持隐藏，白柱和 T20 的摆位检查以 v1 为准。
- 保留库文件、根集合和相对路径。设备原点一般位于底面中心，设备组与机械臂沿用其现有基准。
- 新加外观资产时同步调整[检查脚本](../scripts/check_scene.py)和索引。公开版使用程序材质，当前检查会拒绝有文件路径或已打包的图片。
- 保存后在独立进程重开，按[协作指南](../docs/collaboration.md)检查现场全景和俯视图。
