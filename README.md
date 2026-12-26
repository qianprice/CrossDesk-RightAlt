# CrossDesk 右Alt · Android ARM64

给使用安卓平板外接键盘、远程操作 Windows 的人。按下空格右侧的 Alt 时，电脑收到独立的右 Alt。左 Alt 继续沿用原有行为。可用于测试豆包输入法的长按说话，也适用于区分左右 Alt 的其他快捷键。

**非官方社区测试版**，基于 [CrossDesk 1.7.13-4](https://github.com/kunkundi/crossdesk/releases/tag/v1.7.13-4-20261221)，修改于 2026-12-26。支持 Android 8.0 及以上 ARM64 手机和平板。沿用上游 GPLv3 许可和第三方声明。没有新增权限、常驻按键监听或额外的音频采集。

[下载测试版 APK](https://github.com/qianprice/CrossDesk-RightAlt/releases/download/v1.7.13-4-rightalt.2/CrossDesk-RightAlt-2-arm64.apk) · [发行记录与校验值](https://github.com/qianprice/CrossDesk-RightAlt/releases/tag/v1.7.13-4-rightalt.2) · [改动对照](right-alt.patch)

## 试用版 2

可直接升级旧的「CrossDesk 右Alt」，无需卸载。电脑端保持原版本。安卓外接键盘的右 Alt 默认独立发送，不依赖 Win 键或其它组合键。每次连接后首次识别到右 Alt，平板会短暂提示「已识别右 Alt」。这表示客户端收到按键，不能证明 Windows 应用接受了按键。

- 在 Windows 会话中，打开「悬浮菜单 → 按键映射」，可查看独立右 Alt 说明。可选勾选「同时将外接键盘 F8 映射为右 Alt」并保存。默认关闭，开启后该键在 Windows 会话中不再发送 F8。取消勾选即可恢复。
- 屏幕键盘常用栏新增「右Alt+空格」快捷按钮，向 Windows 发送免按组合键。不会自动开启共享麦克风。
- 增加部分键盘保护套的兼容处理，识别安卓上报的右 Alt 及对应的右侧扫描码。若系统拦截按键、键盘只上报左 Alt，或电脑应用忽略远程模拟输入，仍可能无法触发。本版本不安装驱动、不改系统或其他程序的快捷键。

## 第一次使用

1. 安装「CrossDesk 右Alt」。应用 ID 为 `cn.crossdesk.mobile.rightalt`，使用独立签名，可与原版共存。配对、设备记录和权限要重新设置。
2. 断开旧版会话，连接 Windows 电脑。使用外接实体键盘，按键映射保留原始 Alt。先打开悬浮菜单的「共享麦克风」并允许录音。切到后台再回来需要检查共享是否仍然开启。
3. 在电脑上切换到豆包输入法，确认「长按模式」用右 Alt。在记事本点出光标，长按右 Alt 说话再松开，检查能否出字。再试左 Alt，确认不会唤起语音。只有录音框出现但没有声音时，再核对 Windows 输入设备 `CABLE Output (VB-Audio Virtual Cable)`。
4. 如果键盘固件或安卓系统未把右 Alt 单独送到应用，这个修改无法还原它。应用内的触屏 Alt 仍按原来的组合键方式工作。不要用上游 APK 覆盖此版本，独立签名无法互相升级。要恢复原版只需断开测试版并打开原版。

## 改动与验证

Android 的 `RemotePhysicalKeyboard` 保留上游输入法转发与组合键判断。仅在主机为 Windows 且事件来自外接实体键盘时，把 `KEYCODE_ALT_RIGHT` 作为 `VK_RMENU (0xA5)` 发送。按下时保存实际键值，正常松开、失焦、断开键盘时按同一键值释放。主要修改位于 [RemotePhysicalKeyboard.java](apps/android/app/src/main/java/cn/crossdesk/mobile/RemotePhysicalKeyboard.java) 和 [MainActivity.java](apps/android/app/src/main/java/cn/crossdesk/mobile/MainActivity.java)。此外还更新了 KeyboardMappingDialog 和 RemoteKeyboard。清单仅修改显示名，打包时单独指定应用 ID。

18 项 JVM 模拟测试通过，涵盖长按去重、左右分离、右 Alt + 空格和焦点切换。通过 APK v2/v3 签名、16 KB 原生库对齐、原版权限比对及原生库逐字节校验。未完成安卓平板到 Windows 输入法的真机端到端验证。

## Build

本仓库提供完整的安卓 Java 源码与资源、按键补丁、测试和打包脚本。构建依赖 JDK 17、Python 3.10+、Android SDK Platform 36.1、Build Tools 36.0.0。设置 `JAVA_HOME`，准备一个别名为 `rightalt` 的个人签名库。用本地安全方式设置 `ALT_STOREPASS`，私钥及密码不应提交到 Git。

从 [上游正式发布页](https://github.com/kunkundi/crossdesk/releases/tag/v1.7.13-4-20261221) 取得 `crossdesk-android-arm64-v1.7.13-4-20261221.apk` 并保存为 `upstream.apk`。构建脚本核对原包 SHA-256 和签名，重新编译全部 Java 与资源，仅复用官方 ARM64 原生库、许可及说明资源。将下列示例中的 SDK 路径替换为自己的路径。

```sh
python test_keys.py "$ANDROID_HOME/platforms/android-36.1/android.jar"
python build.py --base upstream.apk --tools "$ANDROID_HOME/build-tools/36.0.0" --platform "$ANDROID_HOME/platforms/android-36.1/android.jar" --keystore rightalt.p12 --output RightAlt.apk
```

完整原生源码和编译配方可从以下固定版本取得。

- [CrossDesk 0fb3dc99](https://github.com/kunkundi/crossdesk/tree/0fb3dc99f1ac5d9f665a0e192d2375912cec385a) · [Android 构建说明](https://github.com/kunkundi/crossdesk/blob/0fb3dc99f1ac5d9f665a0e192d2375912cec385a/apps/android/README.md) · [原生构建脚本](https://github.com/kunkundi/crossdesk/blob/0fb3dc99f1ac5d9f665a0e192d2375912cec385a/apps/android/scripts/build_native.py)
- [MiniRTC c2119825](https://github.com/kunkundi/minirtc/tree/c21198257bff6e130f572de8a326f3860ba0b75c)
- [GPLv3](LICENSE) · [上游隐私说明](PRIVACY.md) · 原作者 DI JUNKUN 及上游贡献者。修改版使用独立签名，与原作者无隶属关系。

安装包 SHA-256 为 `aeb967e109e78178b0c3b5ee65d462fb51dfafb6f4e8c24d46f0cbe20dc72cc9`。签名证书 SHA-256 为 `7b056faaf72333e958326c32335abf3e672d5704d8d6cabea469423a1cf22026`。

