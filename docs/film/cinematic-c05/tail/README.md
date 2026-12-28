# C05 后段 · D04 展台接入第 27 幕

只重绘第 26 幕末尾和转场前段，随后沿用上一版后段。模板、图片、视频和字体均由使用者在本地提供。

## 运行

采样使用 Node.js、Playwright 和本机 Chrome。编码使用 Python 3.11 以上标准库及支持 libx264、framehash 的 FFmpeg。在本目录执行，示例中的文件名可替换为本地路径。两个输出均需使用新名称，父目录须已存在。

```sh
node capture.cjs --template deck.html --stage stage.png --out shots
python3 encode.py --frames shots --previous previous.mp4 --out tail.mp4 --ffmpeg ffmpeg
```

- `deck.html` 是受信任、自包含的旧版离线导出模板，已隐藏网页控件，具有 `src26` 全景槽、`window.meta` 和 `window.captureTick`。脚本在内存中适配页面，关闭网络访问。模板的绘制代码或机位变更后需重新对齐。
- `stage.png` 是 D04 末帧的 1920 × 1080 RGB 全景，已含结语。设备描边与背景共用轴心 (1252, 528)，推镜抵达原焦点 (986, 611)。文字沿原时序消隐。
- `previous.mp4` 是从第 26 幕尾部起算的旧后段。要求 1080p48、H.264、BT.709 有限范围、1/48000 时间基，且视频参数集与新片段兼容，零基第 216 帧是闭合 GOP 的 IDR。输出仅保留视频轨。

已有采样可直接执行第二步。`0000.png` 为停留 1.5 秒的全景，`0001.png` 至 `0103.png` 按 24 fps 采样 4.3 秒转场，`0104.png` 为第 27 幕到位帧。每个采样显示两帧。设备投影宽度回到原轨迹后，脚本在下一个 72 帧 GOP 边界接回旧片，并核对视频包和时间戳。

可向第二步追加 `--reference old-shots`，逐字节核对新旧两组 `0055.png` 至 `0104.png`。此检查要求浏览器、字体与 PNG 编码一致。未提供旧采样时，请目检描边、结语、版权行及接点前后的连续性。
