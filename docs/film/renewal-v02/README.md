# DCS Lab → EZY LAB · 实验室焕新预演 02

[下载预演压缩包](renewal-v02.zip)，解压后用 Chrome 或 Edge 打开 `renewal-v02.html`。压缩包只有这一个文件。481 帧画面和播放器均已内嵌，无需联网或安装插件。

按 **P** 从斜俯视开始连播，全程约 41 秒。镜头沿北门蓝垫进入双桌区，绕过白柱切换布局，再从绘生主平台升到西南角。请留意门扇开启时的视线，以及过柱后能否辨认展台与环屏的相对位置。

![从左到右、从上到下为房间全景、北门、双桌、过柱、环屏与展台、第一排设备、绘生主平台和西南角](preview.jpg)

## 如何浏览

| 操作 | 效果 |
| --- | --- |
| 滚轮或拖动画面 | 前进或后退，可反复查看过柱转场 |
| 底部圆点、方向键、空格或 Shift + 空格 | 在七处停点间切换 |
| Home / End | 跳到首帧或末帧 |
| P / F | 连播或暂停 / 切换全屏 |
| 点击右下角倍率 | 循环切换 1×、1.25×、1.5×、0.75×。窄屏可横置查看 |

[查看过柱转场的 15 个画面](transition.jpg)。从双桌与白柱至测序展台，默认运镜约 10.1 秒。镜头暂停在环屏前时，细胞与双螺旋仍实时转动。系统开启「减少动态效果」时，持续动画会暂停。绘生正面默认停留约 2.4 秒。

## 画面依据

- 第 0–231 帧使用 [1.0 双桌与 T7 试摆](https://github.com/LiShopping/DCS-lab/tree/7af87c315c6c1df0d97fb29a2c9cea50cb0999f8/blender)。北门开合是预设动画。
- 第 232–480 帧使用 [第 22 版公开规划](https://github.com/LiShopping/DCS-lab/tree/060307d7c77bcfc46b7dd805e86392e98921cae7/docs/issue-2-v22)（[PR #13](https://github.com/LiShopping/DCS-lab/pull/13)）。沿用三面环屏，背景和动态细胞均由程序生成。

本版供 [#5 运镜、渲染与预演](https://github.com/LiShopping/DCS-lab/issues/5) 后续讨论，独立于[第一版](https://github.com/LiShopping/DCS-lab/pull/14)。[设备排布 #2](https://github.com/LiShopping/DCS-lab/issues/2) 仍待确认。片长、分镜和屏幕内容仅供试看，实际安装和联通情况需另行核实。

## 可选复现

播放压缩包中的 HTML 可跳过本节。复现使用 Blender 4.5 LTS、Node.js 24 和 Python 3.12。以下命令从本分支仓库根目录运行。第 22 版的 `blender/` 与 `7af87c3` 一致，两段共用一个独立工作树，无需合入其他 PR。

```sh
git fetch --no-tags origin 060307d7c77bcfc46b7dd805e86392e98921cae7
git worktree add --detach scratch/v22 060307d7c77bcfc46b7dd805e86392e98921cae7
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P docs/film/renewal-v02/check_path.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P docs/film/renewal-v02/flight.py -- approach
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P docs/film/renewal-v02/flight.py -- upgrade
npm install --prefix docs/film/renewal-v02 --no-save --package-lock=false sharp@0.35.5 playwright@1.62.1
node docs/film/renewal-v02/build.cjs
python docs/film/renewal-v02/pack.py
```

[相机路线与门扇动作](route.py)、[场景与材质](flight.py)、[屏幕底图](led.py) 和 [实时细胞](model.js) 可分别调整。渲染只改内存中的场景，输出写入 `renders/renewal-v02/`。已有同名帧、HTML 或 ZIP 时会停止，重复构建请使用干净副本。优先使用 OptiX，末尾追加 `--cpu` 可选 CPU。不同硬件和降噪器可能产生细节差异。

### 浏览器复核

使用已安装的 Chrome 与 Edge 检查新构建的预演。将命令中的 HTML 路径换成解压后的文件即可复核下载版。未重新渲染时去掉 `--compare`。加 `--preview` 可在输出目录下生成两张预览图。

```sh
node docs/film/renewal-v02/verify.cjs renders/renewal-v02/renewal-v02.html --compare
node docs/film/renewal-v02/verify.cjs renders/renewal-v02/renewal-v02.html --edge
```

## 本次验收

| 项目 | 结果 |
| --- | --- |
| 场景 | Blender 4.5.18 LTS 通过两套公开场景检查。按每 0.1 帧核对虚拟相机中心与静态物体的包围盒，通过北门时门扇已开启 |
| 打包 | ZIP 仅含一个 HTML，解压后与构建结果逐字节一致。481 张 JPEG 去除注释后，解码像素与本次渲染逐帧一致 |
| Chrome 159 离线实测 | 载入 481 帧，默认连播 41.17 秒，过柱 10.16 秒，绘生正面停留 2.40 秒 |
| Edge 159 离线实测 | 载入 481 帧，默认连播 41.14 秒，过柱 10.14 秒，绘生正面停留 2.40 秒 |
| 交互 | 七处停点、四档倍率、滚轮、正反向拖动、键盘、全屏、打断连播、暂停时细胞运动与八种窗口尺寸均通过。无外部请求或页面错误 |

ZIP 的 SHA-256 为 `7cbf5ad6c4c44392fcc200f0c354fd686fac34f425872d1bb87d88562bba40e6`。解压后 HTML 的 SHA-256 为 `54e516449939395df1db1b6ff300d868cbbb3e4ba461aec8bff81c9103750162`。
