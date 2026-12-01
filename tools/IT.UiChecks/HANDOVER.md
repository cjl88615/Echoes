# IT.UiChecks 交接与 CI 入口

## FACTS
- 测试工具引用真实 `../../Echoes.csproj`，assembly `IT.UiChecks`；Avalonia.Headless 12.1.4。
- 来源基线 `4be7762304c710147ca3fbee888d69fb3544f70a`，业务代码零修改。每次运行保存 source commit + 全部受测 CS/XAML/csproj/本地化 JSON/许可 SHA256，并校验运行后源文件未变。
- 使用真实 App.Initialize 的编译 App.axaml、真实 MobileShellView、AboutView、ToolViews 路由与 VM。不运行 App.OnFrameworkInitializationCompleted，不启动 DDNS/应用启动服务。Updater 的非本地化状态置 Checking，阻止 Loaded 自动请求；所有运行另在 `unshare -n` 网络命名空间内，防止构造函数的后台行为接触 LAN、外网或账号。
- AppStorage.TestDir 在 App/Profile/Localization 首次访问前设置，为本次 evidence 下唯一空目录；不读取真实用户 profile。Profile 自动生成的隔离密钥不提交。

## PATHS / TESTS
在仓库根执行：

```sh
python3 tools/IT.UiChecks/run.py
```

依赖 Linux `unshare -n` 权限（当前以 root 实跑），Python3 与 .NET SDK。默认 dotnet `/root/.hermes/cache/it-android-build/dotnet/dotnet`，可用 `IT_DOTNET` 指定；NUGET_PACKAGES / DOTNET_CLI_HOME / TMPDIR 尊重已设置值。net8 目标允许 Major roll-forward，当前 SDK 10.0.404 实际构建并运行。

脚本强制核对指定 NAS CIFS 身份；这是此受约束仓库的安全门，非任意路径通用 runner。CI 要沿用该挂载与具备 network-namespace 权限，否则应显式报环境阻塞，不应绕过安全门。

每次唯一 evidence 目录保留 build.log、三个进程 log/JSON、source.json、summary.json，任何断言失败退出非零；不重跑普通734测试。运行 build 后直接 dotnet DLL，避免每个恢复进程再次构建。

## EVIDENCE / COUNTS
最新有效：`evidence/20261201T135624685617Z/summary.json`。
- build exit 0；fresh exit 1；restore-en exit 0；restore-zh exit 0；总退出码 1。
- **123 条断言：122 PASS、1 FAIL**；fresh 109 条、两个新进程各7条。
- 三个真实 PID 分别为 1817674、1819682、1819819。
- 23 个工具视图实际创建（22个导航项，DATA 下 HISTORY/BACKUP 分别创建）全部通过；加 About 共24视图的实际控件中文→英文和切回全部通过。每个视图至少一个变化文字须匹配真实嵌入词典中英 pair，而非仅检查任意文本变化；不代表该视图每个标签均覆盖。
- 1707 个嵌入资源逐键验证中文、英文、切回中文；Profile 新进程恢复英文和中文通过。
- About 中实际语言按钮绑定的 command 执行；Ping AutoCompleteBox 真实双向输入和原始字符串、PingVM 引用不变通过；About 原 MIT License 资源打开并与 VM 返回内容一致通过。
- 唯一保留 FAIL：`header-PING`，首次已选 Ping 的 `MobileShellView.PageTitle` 为 null（导航切换到其他工具的 header 正常，后续语言切换/header 更新通过）。这是此 harness 中的真实观察；未修改业务修复，交由主模型定位，不推断 Android 真机必现。
- 首次尝试 `evidence/20261201T135348626070Z` 原样保留：115条，113 PASS/2 FAIL。除同一初始 header 问题外，许可检查错误假设 GPL；读取真实资源发现 MIT 后，仅修正测试 oracle 为 MIT，并加强逐键资源/每视图词典 pair 检查。未改业务和原始失败记录。

## CHANGES
只有 `tools/IT.UiChecks/`：csproj、Program.cs、run.py、.gitignore、本交接、两次真实运行的 JSON/log。bin/obj/__pycache__/isolated-profile 不提交。不改根项目、AGENTS、其他源码，不 push。

## RISKS / UNKNOWNS / DO_NOT_CONCLUDE
- Headless Linux 不证明 Android 真机、字体形状/中文缺字、触摸、IME、视觉排版、APK签名、Android生命周期或实际网络工具功能。
- skipped App startup 服务是明确边界，不替代生产启动验收；Updater Checking 为安全注入，不是更新功能通过。
- 未执行 Ping/扫描/请求等业务命令；只有构造、布局、导航和本地化。隔离网络可能使原工具的自动信息加载失败，这不代表真实联网故障。
- 控件快照检查已采集文本原样切回，另验证全资源词典；并非所有 tooltip/menu/template 分支穷举。未提供截图或像素断言。
- 初始 header FAIL 根因尚未定位，不能宣称全绿、不能仅为刷绿改变业务/断言。

## ROLLBACK_NOTES
仅独立工具提交，可由主模型 cherry-pick；撤销工具提交不影响业务。工作树中的 bin/obj 和两个 evidence 的 ignored isolated-profile 是测试数据，可在不再需要复核后按准确路径删除；不可删除真实用户配置。运行本工具不会发布或 push。因授权仅允许 tools 内写入，此交接置工具目录，未修改根 HANDOVER。
