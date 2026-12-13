Clash Verge 便携版（自编译）—— 使用说明
==========================================

一、怎么用

  1. 解压到任意可写目录。D:\Apps\、桌面、U 盘都行。
     不要放 C:\Program Files（只读，写不了配置）。

  2. 双击 clash-verge.exe 即可。

     这个包改过一处源码：程序启动时如果发现 exe 同级存在 data 目录，
     就把「应用数据目录」整个指向 data\。订阅、规则、日志、备份、
     单实例锁全部落在 data\ 里。
     
     所以不需要任何启动脚本、不需要目录联接、不写 %APPDATA%。
     整个文件夹拷走就能用，配置跟着走。

  3. ClashVerge-Portable-Start.bat 是可选的，只在一种情况下用：
     想让本目录自带的 WebView2 生效（见第四节）。
     目标机有系统 WebView2 时，直接双击 exe 就行。

  4. TUN 模式：右键 exe（或 start.bat）→「以管理员身份运行」。
     本包不含 clash-verge-service，TUN 只能靠管理员权限。


二、data 目录

  data\        全部配置与订阅。第一次运行会自动生成目录结构。
  删掉 data\    程序回落到 %APPDATA%\io.github.clash-verge-rev.clash-verge-rev，
               变成和官方版一样的非便携行为。


三、会写的注册表（只有这三处，且都由你自己点开关触发）

  1. 系统代理  HKCU\...\Internet Settings\ProxyEnable 等 4 个值
     开「系统代理」才写，正常退出会自动清。
  2. 开机自启  HKCU\...\CurrentVersion\Run
     开「开机自启」才写，默认关。
  3. TUN 模式  创建虚拟网卡（wintun），关掉即消失。

不开这三项 = 注册表零写入。不装服务、不写卸载信息、不注册 clash:// 协议。


四、WebView2

  目录里如果带 webview2\，说明打包时选择了内置运行时（微软 fixed-version
  部署方式）。它不被安装、不写注册表，只在运行时通过环境变量
  WEBVIEW2_BROWSER_EXECUTABLE_FOLDER 指过去。

  想确认是否真的在用内置运行时：
    启动后执行
      Get-Process msedgewebview2 -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Path
    路径指向本目录下的 webview2\ 就说明生效了。

  不想要这 180MB 的话，直接删掉 webview2\ 目录，
  程序会改用系统 WebView2，功能完全一样。


五、已知问题

  - 本包只带稳定版内核 verge-mihomo。界面里切到 Alpha 内核会报错。
  - 不能和官方安装版同时运行，单实例锁 / 系统代理会互相打架。
  - 系统代理开着时强杀进程，代理可能残留，表现为上不了网。
    恢复：设置 → 网络和 Internet → 代理 → 关掉手动代理。
  - TUN 异常退出可能残留路由，表现同样是断网。
    恢复：重新开一次 TUN 再正常关掉。
  - WebView2 的缓存（EBWebView）仍然写在
    %LOCALAPPDATA%\io.github.clash-verge-rev.clash-verge-rev\ 下，
    几十 MB，纯缓存，删了无副作用。
  - 系统要求：Win10 1803+ / Win11，x64。


六、跟版

  新版本出来后重新跑一次 GitHub Actions，或用 7-Zip 解官方 setup，
  把 clash-verge.exe、verge-mihomo.exe、resources\ 覆盖进本目录。
  data\ 不要动。
