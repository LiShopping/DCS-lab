# C05 前段 · 第 1–15 幕

前段共 4,743 帧，48 fps，98.8125 秒。帧号从 0 起算，含进入第 16 幕的过渡。下一段从整片 F4743 接自己的 F0。

## 本地输入

- 需另备获授权的 C03 自包含演示模板及其内嵌片对应的独立 MP4。第 10、13 幕的图文、其余画面和原始缓动均由模板提供。使用可信原版，模板接口变动会影响渲染。
- 使用 Node.js 20+、可由 Node 加载的 Playwright、支持 H.264 的 Chrome、Python 3.11+ 和带 libx264 的 FFmpeg。验收采用 Playwright 1.62.1、Chrome 159 和 FFmpeg 9.0。
- 在本目录执行。将 `DECK`、`REEL`、`CHROME`、`FFMPEG` 分别设为上述模板、独立片、浏览器和编码器的文件路径。将 `WORK` 设为本地新目录路径，父目录须存在。

```sh
node render.cjs --deck "$DECK" --reel "$REEL" --browser "$CHROME" --out "$WORK"
python3 encode.py --frames "$WORK/frames" --timeline "$WORK/timeline.json" \
  --reel "$REEL" --ffmpeg "$FFMPEG" --output "$WORK/head.mp4"
```

只核对画面时，给第一条命令加 `--sample`，单独使用另一新目录。抽取 37 帧，涵盖各幕起点、过渡中点、公转和入场接点。抽样结果不能直接编码。已有完整的 `f00000.png` 至 `f04742.png` 和对应时间线时，可直接运行第二条命令。

## 时钟与输出

- `prepare.cjs` 核对内嵌片，临时插入时钟和 `orbit.cjs` 的轨道、标签计算。浏览器离线运行，结束时移除临时模板。画面与时间线含授权内容，留在本地。
- `render.cjs` 中的 `HOLD_SECONDS` 按幕列出讲解秒数。过渡帧数按原时长乘以 48 后四舍五入。第 14 幕转出时从 F4092 累积相位，每帧增加 0.092 / 48 弧度。第 15 幕从 F4258 停留 7 秒，F4594 转出时继续公转。入场只显示内嵌片首帧。
- `encode.py` 输出 1920 × 1080、H.264 High、BT.709 电视范围、yuv420p 的无声 MP4。采用闭合 GOP，核对参照片配置、帧间隔和各幕起始关键帧后才落盘。编码输出需支持硬链接，不覆盖已有文件。
