# IT Android 项目交接

## 当前维护版本

- 仓库：<https://github.com/cjl88615/Echoes>，默认分支 `master`。
- 唯一交付平台：Android。产品名 **IT**，首次默认简体中文，可即时切换 English 并持久保存。
- 包名 `com.cjl88615.it`；版本 **1.0.1**；version code **2**；最低 API **23**、目标 API **36**。
- 发行 ABI：`arm64-v8a` 和 `armeabi-v7a`。实际 APK 必须由产物检查读取，不能根据 `-r` 或目录名推断。
- 本轮基线：`b2c5b87c6edfc9b4a8c3ebcfad41cc0c68aa3f74`。该基线已包含 Android-only、IT 品牌和双语定制；本轮在其上优化，不重置为上游项目。

## 不能破坏的边界

- 保持独立包名、已有发行签名和升级版本序列。不生成替代发行密钥，不把密钥、密码或用户配置提交源码。
- 原 MIT LICENSE 按字节保留；SHA-256：`b831c393162245ddff41c2ccd389a6a47cf60cdcaf40600a7ba2a1d9124d2bf4`。离线许可与第三方声明继续随应用和产物交付。
- 保留原 34 个测试源文件及其断言、主动 LAN 测试条件和能力检查；新增测试覆盖实际修复。
- 保留内部 `Echoes` 程序集、namespace、`avares://Echoes/...` 和既有配置/备份格式。
- 只交付 Android，并不要求删除网络引擎为 Linux 回归测试所需的宿主适配。共享测试库不可打包或发布成桌面产品。

## 本轮改动

### 安卓结构与资源

- 删除无产品入口的桌面 MainWindow、MainView、桌面多标签控件和工具启动器目录。
- 从桌面文件中完整提取手机仍使用的按需加载路由到 `Views/ToolViews.cs`；保留 22 个导航入口、23 个工具、输入和运行状态保持、窄屏滚动及接口刷新缓存。
- 删除 App 的桌面生命周期、托盘启动钩子与关于页的桌面文件夹入口；Android 的启动、后台持久化与单视图生命周期保持。
- 删除七个无使用者的桌面图标/宣传素材。六个素材原本就被构建排除，因此源码减少不能等同于 APK 减少同样大小。
- 移出历史生成的 UI 证据文件；以后由忽略目录和 Actions 产物保存，Git 历史仍可追溯。

### 实际运行修复

- `BootReceiver` 使用独立的开机交接保活原因，避免完成交接时误释放运行监控的 CPU 要求。
- `BackgroundGuard.Release` 的不匹配/重复释放不再移除其他工具的任务。
- 保活需求只在平台接受后缓存；前台恢复会重试失败的需求/通知更新，而不会重复启动已有服务。
- Android API 23–29 补齐浅色系统栏图标，保留已有系统 UI 位；API 23–25 的导航栏保持可读的深色背景。
- `LocalizationService` 使用 Avalonia `ResourceDictionary.SetItems` 一次更新整套语言资源，避免 1,707 次全树资源通知。直接键查找、主题资源、输入、ViewModel 与语言变更事件顺序保持。

### 工程、构建与文档

- `global.json` 固定 SDK 10.0.404 的同功能带补丁选择；`Directory.Packages.props` 集中现有依赖版本，没有借机升级 NuGet 包。
- 解决方案包含 Android 产品与共享回归项目。
- 平台/本地化检查支持浅克隆，使用已记录的法律、测试源和手机导航基线，不再要求所有 Helpers 永远字节不变。
- 新 APK 检查读取真实包名、应用名、版本、SDK、ABI 和 ZIP CRC，生成动态文件名、`build-info.json` 与 `SHA256SUMS`。
- 发行签名保留 v1/v2/v3，改为 16 KiB ZIP 对齐并再次核验；该检查不等于所有 native ELF 或 16 KiB 设备已验收。
- README 增加四张真实共享 UI 渲染图；完整使用与开发说明位于 `docs/`。图片不是 Android 真机截图，不包含伪造的探测结果。

## 本地验证记录（2026-12-01）

以下是本轮真实执行的结果，不继承旧交接书的通过数字：

| 检查 | 结果 |
| --- | --- |
| 共享 C# Release 编译 | 成功，0 警告 / 0 错误 |
| 全部共享测试 | 742 项：710 通过、2 失败、30 按既有条件跳过；Errors 0 |
| 新增 BackgroundGuard 回归 | 8 项包含在上述执行中，均通过 |
| 真实 Avalonia UI / 语言 / 重启恢复 | 三个独立进程，124 PASS / 0 FAIL；源码哈希前后一致 |
| 文档图片生成 | 四张 PNG 均由真实手机布局控件 + Skia 生成，并人工检查 |
| 平台静态约束 | 95 项通过，原 34 个测试源与 MIT 完整性通过 |
| 本地化静态检查 | 27 个 XAML、2,394 处资源引用、1,707 个键；通过 |
| APK 辅助脚本测试 | 8 项通过 |
| Markdown 本地链接及 diff 空白 | 通过 |
| Android C# 编译 | 成功生成 Android Echoes.dll；既有平台 API / XML 注释警告保留 |
| 本机完整 APK 打包 | 未完成：沙箱禁止 MSBuild task host 所需的 Unix socket，触发 MSB4216 / MSB4027 |

两个共享测试失败均为 `NetIfaceLiveTests` 的本机接口枚举断言。使用相同运行时对**未修改的基线提交**执行同类测试，复现相同两处失败；测试源和 `Helpers/NetIface.cs` 哈希一致。另一个不依赖本项目的最小 .NET 程序调用 `NetworkInterface.GetAllNetworkInterfaces()`，直接得到 `NetworkInformationException: Operation not permitted`，确认当前执行环境拒绝接口枚举。未新增跳过规则或删改断言。

完整 APK 验证交给仓库 [Android Actions](https://github.com/cjl88615/Echoes/actions/workflows/android.yml)；判断云端结果时请核对相应提交/PR的运行记录。仅有本地 C# 编译或静态检查，不代表 APK 已生成。

本轮没有 Android 真机/模拟器验收。共享控件检查不证明原生系统栏、触摸、IME、锁屏监控、开机广播或各网络功能已通过真机测试。

## 复验入口

```sh
dotnet build Echoes.Tests/Echoes.Tests.csproj -c Release
dotnet Echoes.Tests/bin/Release/net8.0/Echoes.Tests.dll
python3 scripts/test_localization.py
python3 Echoes.Android/tools/verify_platform.py
python3 -m unittest discover -s scripts/tests -v
python3 tools/IT.UiChecks/run.py --screenshots docs/images
```

静态平台检查需要 PyYAML；UI 检查需要 Linux 网络命名空间权限，不能静默取消网络隔离。临时配置目录 `isolated-profile*` 不提交、不上传。完整命令与环境说明见 [开发指南](docs/DEVELOPMENT.md)。

## 发行与持续集成

- PR 或非默认分支手动构建只提供 unsigned APK，不能直接安装；不读取发行签名步骤的 Secret。
- 默认分支可信构建只有三个签名 Secret 全部存在才签名；三项全部未设置则保留明确标注的 unsigned 产物，部分缺失则报错。
- 使用已有 `IT_ANDROID_KEYSTORE`、`IT_ANDROID_KEYSTORE_PASSWORD`、`IT_ANDROID_KEY_ALIAS`，不更换发行身份。
- Actions 产物包含 APK、实际包元数据、SHA256SUMS 与法律声明，保留 14 天；不会自动公开发布 Release。
- 回归 CI 保留 .NET 8、.NET 10 和具备权限时的原 Linux capture / LAN 检查。显式选择已安装的 10.x 运行时并禁止向更高主版本滚动；提权执行时显式传递原有 LAN 测试开关。

## 后续维护与回退

优先在 Android 6–10 与较新 Android 设备检查浅色系统栏、语言切换、启动/停止多个后台任务、锁屏和开机恢复；再确认现有签名的覆盖升级与备份恢复。

回退使用对应提交的 `git revert`，保留公开历史。源码回退不会恢复手机已删除的私有数据；APK 覆盖升级仍须保持签名并增加 version code。

本轮没有变更用户服务器、数据库或其他生产服务，也没有上传 APK 到第三方扫描服务。
