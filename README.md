> [!CAUTION]
> 本项目未经过充分测试，使用过程中可能会产生一些意想不到的问题。
> This project has not been fully tested and may cause unexpected issues during use. English below is machine translated.

# 客制化加载界面 · Loading Customizer

这是一个 Left 4 Dead 2 的海报自定义工具，允许通过设置图像来替换战役、安全屋、连接服务器时的加载背景，并一键打包为 VPK 安装到 addons 目录，帮助你实现背景图自由🎉🎉🎉。

This is a customization tool for Left 4 Dead 2. It allows you to replace the loading backgrounds for campaign, safehouse, and server connections by setting images, and package them into a VPK installed into the addons directory, helping you achieve loading screen freedom 🎉🎉🎉.

## 工作原理 · How It Works

本项目依赖 Left 4 Dead 2 Authoring Tools 提供的 `vtex.exe` 和 `vpk.exe`处理图像和最终打包。如果你不知道这是什么，可以看下[这个](https://blog.laoyutang.cn/l4d2/vpk-tools#%E5%87%86%E5%A4%87%E5%B7%A5%E5%85%B7)。

This project relies on `vtex.exe` and `vpk.exe` provided by the Left 4 Dead 2 Authoring Tools to process images and perform final packaging. If you do not know what these are, take a look at [this](https://blog.laoyutang.cn/l4d2/vpk-tools#%E5%87%86%E5%A4%87%E5%B7%A5%E5%85%B7).

我已将这两个工具放在了仓库中，**如果你本地没有这两个工具，需要将其手动放到 `Steam\steamapps\common\Left 4 Dead 2\bin` 目录下**。

I have placed these two tools in the repository. If you do not have these two tools, you need to manually place them in the `Steam\steamapps\common\Left 4 Dead 2\bin` directory.

## 图像尺寸

L4D2 要求海报的长宽比必须是 1024x1024 或 2048x1024。其中前者用在窄屏（显示器长宽比 4:3）设备上，后者用在宽屏（显示器长宽比 16:9）设备上。

L4D2 requires the poster aspect ratio to be 1024x1024 or 2048x1024. The former is used on narrow-screen devices (display aspect ratio 4:3), and the latter is used on widescreen devices (display aspect ratio 16:9).

默认加载图（连接服务器时的加载背景）例外，它只支持 1024x1024。

The default loading image (the loading background when connecting to a server) is an exception; it only supports 1024x1024.

你提供的图像会被程序做【等比缩放 + 中心裁剪】以满足要求，如果你对程序处理的结果不满意，可能需要自行调整尺寸。

The image you provide will be processed by the program with 【proportional scaling + center cropping】 to meet the requirements. If you are not satisfied with the result, you may need to adjust the dimensions yourself.

## 文件结构 · File Structure

    <your_vpk_name>.vpk
    ├── addoninfo.txt
    ├── addonimage.jpg
    ├── materials/
    │   └── vgui/
    │       ├── loadingscreen_campaign1.vtf / .vmt
    │       ├── loadingscreen_campaign1_widescreen.vtf / .vmt
    │       ├── loadingscreen_default.vtf / .vmt
    │       ├── ...
    │       └── common/
    │           └── loading_background.vtf / .vmt
    └── resource/
        └── ui/
            └── transitionstatssurvivor.res

## 打包 · Packaging

```bash
pyinstaller --onefile --windowed --name "LoadingCustomizer" main.py
```

## 贡献者 · Contributors

- FomalhautLing: 提主意的 / Came up with the idea
- Deepseek: 干活的 / Did the work

## 许可 · License

MIT
