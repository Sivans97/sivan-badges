# Sivan Badges

深色玻璃胶囊风格的资源卡片 Badge 包，Xperience / Nuvio 格式，共 38 个标记。
深色胶囊在浅色、深色界面下都清晰；4K / REMUX / Dolby Vision / Dolby Atmos / IMAX Enhanced 用金色字标点缀，其余克制白字，左侧小圆点按分组着色（画质金、来源蓝、视频紫、音频青、版本红、语言绿）。

![预览](preview.png)

## 使用

在 App「资源卡片 Badge → 添加 Badge 包」里粘贴：

```
https://raw.githubusercontent.com/Sivans97/loon-sub/main/badges/badges.json
```

## 标记清单

- 画质：4K（2160p/UHD）、1080p、720p、480p
- 来源：REMUX、BluRay、WEB-DL、WEBRip、HDTV（REMUX 时不重复出 BluRay）
- 视频：Dolby Vision、HDR10+、HDR10、HDR、SDR、HEVC（x265）、AVC（x264）、AV1、10bit、60fps（HDR10+ / HDR10 / HDR 互斥）
- 音频：Dolby Atmos、TrueHD、DTS-HD MA、DTS:X、DTS、FLAC、AAC、7.1、5.1、2.0
- 版本：IMAX Enhanced、IMAX、Criterion、Director's Cut、Extended、Unrated
- 语言：国配、中字（简中/繁中/CHS/CHT）、双语字幕

## 生成方式

徽章图全部由 `badges/tools/generate_badges.py` 程序化绘制（PIL + Montserrat / Noto Sans SC，均为开源字体），
不使用任何现成徽章包的图片。推送后 GitHub Actions 会重新生成 `badges/assets/*.png`、`badges/badges.json` 和 `badges/preview.png` 并提交回仓库。
