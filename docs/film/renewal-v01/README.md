# DCS Lab → EZY LAB · 实验室焕新预演 01

下载 [renewal-v01.html](renewal-v01.html) 后用 Chrome 或 Edge 打开。GitHub 文件页可点 **Download raw file**。一个 HTML 内含播放器和全部 89 张 960 × 540 画面，约 12 MB，断网可看。

试着从双桌位置慢慢向前滚动，等白柱遮住视线后再往回滚。请留意过柱前后的方向是否清楚，以及回望时能否同时认出环屏、测序展台和绘生主平台。

![从左到右、从上到下分别为入口、双桌、过柱转场、环屏与展台、绘生主平台、回望中柱](preview.jpg)

| 操作 | 效果 |
| --- | --- |
| 滚轮或拖动画面 | 沿镜头路线前进或后退 |
| 点击底部圆点，或按方向键 | 在入口、双桌、测序展台、绘生主平台、回望中柱五处停留 |
| 空格 / Shift + 空格 | 下一处 / 上一处 |
| Home / End | 回到入口 / 跳到末尾 |
| P / F | 连播或暂停 / 切换全屏 |

## 画面依据

- 第 0–29 帧使用 [1.0 双桌与 T7 试摆](https://github.com/LiShopping/DCS-lab/tree/7af87c315c6c1df0d97fb29a2c9cea50cb0999f8/blender)。T7 为规划位置。
- 第 30–88 帧使用 [第 22 版公开布局](https://github.com/LiShopping/DCS-lab/tree/060307d7c77bcfc46b7dd805e86392e98921cae7/docs/issue-2-v22)（[PR #13](https://github.com/LiShopping/DCS-lab/pull/13)）。借白柱遮挡切换方案，蓝色光带与粒子用于提示转场。环屏内容仅供示意。

本版供 [#5 运镜、渲染与预演](https://github.com/LiShopping/DCS-lab/issues/5) 后续讨论。设备排布仍待 [#2](https://github.com/LiShopping/DCS-lab/issues/2) 确认，汇报叙事、分镜和最终时长未定。画面不能证明设备已经安装或联通。

## 可选复现

只看预演可跳过本节。以下命令从本分支的仓库根目录运行，使用 Blender 4.5 LTS 与 Node.js 24。先在新工作树检出上述公开版本。该提交的 `blender/` 与 `7af87c3` 一致，两个场景可共用同一套分件。

```sh
git fetch --no-tags origin 060307d7c77bcfc46b7dd805e86392e98921cae7
git worktree add --detach scratch/v22 060307d7c77bcfc46b7dd805e86392e98921cae7
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P docs/film/renewal-v01/flight.py
npm install --prefix docs/film/renewal-v01 --no-save --package-lock=false sharp@0.35.5 playwright@1.62.1
node docs/film/renewal-v01/build.cjs
```

[flight.py](flight.py) 在内存中设置机位、灯光和材质，不保存工程。默认为 Cycles 12 采样，优先使用 OptiX，无可用设备时用 CPU。可在 Blender 命令末尾加 `-- --sample`，先将第 0、29、30、88 帧写入 `renders/renewal-sample/`。完整渲染和 [打包](build.cjs) 输出到 `renders/renewal-v01/`，已有帧目录和 HTML 会触发保护性退出。不同硬件和降噪器可能造成细节差异。

使用已安装的 Chrome 或 Edge 运行 [离线交互检查](verify.cjs)。默认检查随附 HTML，加 `--rebuilt` 检查新打包文件并逐帧比对 JPEG。加 `--preview` 可在完整渲染的输出目录生成六格预览图。

```sh
node docs/film/renewal-v01/verify.cjs
node docs/film/renewal-v01/verify.cjs --edge
node docs/film/renewal-v01/verify.cjs --rebuilt
```
