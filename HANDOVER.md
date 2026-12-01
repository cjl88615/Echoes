# IT Android 项目交接

## 目标与不可改边界

- 维护仓库：`https://github.com/cjl88615/Echoes`，默认分支 `master`。产品只交付 Android，名称 **IT**，提供可持久化的简体中文 / English 选择，首次默认中文。
- 独立包名 `com.cjl88615.it`，显示版本 `1.0.0`，version code `1`；minSdk 23 / targetSdk 36。保留 ARM64 与 ARM 设备配置，实际 APK 的架构须从成品读取，不以命令中的 `-r` 推断。
- 保留网络诊断、Ping / TCP Ping、原 Android 后台服务与原测试目的。禁止用硬编码、删除断言或新增跳过规则制造通过。
- 原 MIT LICENSE 必须按字节保留，第三方声明随应用和安装包附带；去除产品界面、联系方式、宣传和旧更新链接中的上游品牌，不删除法律归属、不重写 Git 历史。内部 Echoes namespace / assembly / avares URI 为资源兼容保留。

## 入口、代码与依赖

- 唯一产品：`Echoes.Android/Echoes.Android.csproj`，.NET 10 Android / Avalonia 12.1.4；WebView 12.1.1、MVVM Toolkit 8.4.2、DnsClient 1.8.0、SSH.NET 2026.0.0。
- 启动：`Echoes.Android/Application.cs`、`MainActivity.cs`；后台：`KeepAliveService.cs`、`BootReceiver.cs`；Android 清单：`Properties/AndroidManifest.xml`。
- 共享 UI：`App.axaml*`、`Views/`、`ViewModels/`；网络和配置引擎：`Helpers/`。`Echoes.csproj` 仅为 net8.0 共享测试库，不能发布桌面产品；`Echoes.Tests/` 保留原 34 个 C# 测试文件。
- 本地化：`Assets/Localization/ui.json` 的 1707 个双语键、`Helpers/LocalizationService.cs`、`ViewModels/MainViewModel.Language.cs` 和 `PingViewModel.Language.cs`。启动创建界面前应用语言；关于页切换更新现有 DynamicResource，不重建 ViewModel 或清空输入。
- `app.language` 通过原 ProfileService 保存并同步 Flush。原始网络结果、服务器返回、用户输入、历史协议日志不作全局翻译。其他高级工具的部分动态状态仍可能为英文。
- IT 图标为 Android 原生 vector/adaptive icon；原许可和第三方声明可在“关于 → 开源许可”中离线展开。
- 更新、源码和问题反馈仅指向本 fork；更新结果的 HTTPS GitHub URL 受本 fork releases 路径限制。尚未创建公开 Release，不以此宣称更新服务已有新版本。

## 本次改动

1. 删除桌面、iOS、Apple/Windows 打包入口与发布工作流；清理上游商店文案、宣传素材和旧品牌图标。共享核心仍用于 Android 与回归测试。
2. 设置 IT 名称、独立包身份、通知标题、手机页头和关于页品牌。
3. 接入中英资源、原位切换及跨进程持久化，补齐静态中文；修复首次打开 Ping 时页头为空的问题。
4. 增加真实 Avalonia headless 检查、静态本地化/平台保护检查、稳定发行签名脚本与 Android-only Actions。
5. 重写 README、隐私说明与本交接书。应用没有本项目运营的账号/分析/广告/远程崩溃收集服务；用户自行启动的诊断及配置的第三方服务仍会联网。

## 构建、签名与持续集成

需要 .NET 10 SDK、Android workload、JDK 21、Android SDK 36；测试另需 .NET 8 runtime 与 Python3/PyYAML。

```sh
dotnet workload install android
dotnet build Echoes.Android/Echoes.Android.csproj -c Release -f net10.0-android -r android-arm64 -p:AndroidPackageFormats=apk -p:AndroidBuildApplicationPackage=true -p:EmbedAssembliesIntoApk=true
```

- Linux 中文路径必须用 `LANG=C.UTF-8 LC_ALL=C.UTF-8`；本次曾真实遇到 Java/D8 的 `InvalidPathException`，环境为 C 时 `sun.jnu.encoding` 为 ASCII。修正区域设置后需继续验证打包，不把更换 JDK 本身说成根因修复。
- CIFS/noexec 工作区的 `BaseIntermediateOutputPath` 应指向本机可执行构建缓存，源码和最终 APK 仍留工作区。
- `.github/workflows/android.yml` 在可信 push/手动运行时先复用 `tests.yml`，再构建并签名；PR 只产未签名包，不传递签名秘密。自动产物不等于自动公开发布 Release。
- `scripts/sign_apk.py` 做 zipalign、v1/v2/v3 签名、apksigner 验证、SHA-256。v1 用于兼容 Android 6；密码通过环境变量，不出现在命令行值中。
- 仓库 Secrets 名称：`IT_ANDROID_KEYSTORE`、`IT_ANDROID_KEYSTORE_PASSWORD`、`IT_ANDROID_KEY_ALIAS`。本机发行身份仅在受保护的 `/root/.hermes/credentials/it_android_signing/`；禁止把该目录内容、私钥、密码或 UI 隔离配置提交/上传为证据。
- UI 证据上传显式排除 `isolated-profile`。以后的升级须保持同一发行密钥，并增加 version code；密钥遗失不能通过换钥覆盖原安装。

## 已执行验证与证据边界

- 共享回归最终复跑：734 项，Errors 0 / Failed 0 / Skipped 2；两个局域网扫描按原规则未设置 `ECHOES_TESTS_LAN=1` 而跳过，实过 732 项。CI 保留原主动局域网与 root capture 检查，不替换断言。
- 真实 Avalonia headless：124 PASS / 0 FAIL，三个独立进程；覆盖 23 个工具和关于页、嵌入资源、中英切换、原输入/VM 保留、中文默认与英文/中文重启恢复、页头及离线法律声明。源码哈希前后相同。
- 平台静态：229 项 PASS；原 34 个测试源文件、网络/shared helper（品牌 AppInfo 除外）及 MIT 与基线一致；权限与 SDK 级别保持。
- 本地化静态：29 个 XAML、2410 处引用、1707 键；2254 处引用有独立中文值，156 处保留技术名/单位/示例或符号。二轮补译 646 条不是全部中文总数，不能据此认定其他键缺失。
- 补充只读复核已完成；采纳 API23 签名兼容和设备/字体验收边界。复核未读取源码，其风险提示不等同于发现实际缺陷。
- 云端实跑已完成：源码 `737850b4d4e55c5044dd0ccfa843ceb8faebc3d6` 的 [GitHub Actions 46668123176](https://github.com/cjl88615/Echoes/actions/runs/46668123176) 中 regression/tests 和 Android 两个 job 均 SUCCESS；已下载真实签名产物，独立校验包名、IT 名称、API23/36、ARM64+ARMv7、v1/v2/v3 和与本机相同的发行证书。云端 APK SHA-256 为 `b8fd7ce4a0809418cdd705e2346b0ba649dffe4f2e386366edffdf60ebedec6a`。不同构建环境的 APK 字节不要求相同；本地与云端产品代码一致，发行身份一致。
- APK Release 本机构建成功（exit 0），生成并检查通用 ARM64 + ARMv7 包；发行签名验证通过，包含 v1/v2/v3，ZIP 全条目 CRC 校验通过。交付产物 `IT-1.0.0.apk` 为 67,097,877 bytes，SHA-256 `0383985a12151530fdf49778a6f0dc59820ded56bee7c7be3139b91d77e70aa3`；另已读回 GitHub 的完整 737 文件 tree 及九项关键文件。
- **没有 Android 真机或模拟器运行记录**：本机无已连接 adb 设备，亦无 KVM。共享控件检查不代表安卓字体、窄屏触摸、IME、后台保活与每个联网工具已实机通过。原 Android 平台 API 分析警告继续保留，不能据此承诺所有高级功能可用。

复验入口：

```sh
dotnet build Echoes.Tests/Echoes.Tests.csproj -c Release
dotnet Echoes.Tests/bin/Release/net8.0/Echoes.Tests.dll
python3 scripts/test_localization.py
python3 Echoes.Android/tools/verify_platform.py
python3 tools/IT.UiChecks/run.py
```

## 恢复与后续

- 改动前准确基线：`df067c488bf7e329bf1381ceef1b4d1ab6dba2c7`；原 LICENSE SHA-256：`b831c393162245ddff41c2ccd389a6a47cf60cdcaf40600a7ba2a1d9124d2bf4`。
- 基线源码已单独归档并核验，备份回执登记号 `BKP-IT-20261201-220831`。完整恢复位置由维护端的 `IT-Android/evidence/backup-receipt.json` 提供，不含在公开源码中。
- 发行签名身份另已做认证加密恢复包并登记 `BKP-IT-SIGN-20261201-223115`，回执为维护端 `IT-Android/evidence/signing-backup-receipt.json`。明文密钥未落 NAS；解密钥仍仅在维护机受保护目录，不宣称已完成独立离线托管。
- 回退用 `git revert <IT 定制提交>`，再跑上述检查；不 reset/rebase 公开历史。新包不会覆盖旧包；卸载/清除数据会删除本应用配置，源码回退不恢复手机私有数据。
- 本次没有部署服务器、数据库迁移或生产服务重启。后续优先在真实 Android 上检查启动、两种语言、字体、Ping/TCP Ping、后台与重启恢复，再扩大高级功能验收。
- 每次改动须同步更新本文件、README、版本与实际测试结果；产品品牌清理不得越过开源许可边界。

## 变更记录

- 2026-12-01：Android-only / IT / 中英选择集成，修复首次 Ping 页头，补充法律声明、验证工具及受保护发行签名配置；本地与云端构建、签名、远端源码读回已完成。最终补记只更新本交接书，不改产品源码，沿用以上已通过的源码版本与实际 APK 证据。真机运行仍未验，不等同于所有手机已验收。
