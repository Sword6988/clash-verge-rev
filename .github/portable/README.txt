Clash Verge 便携版（自编译）—— 使用说明
==========================================

一、怎么用

  1. 解压到任意可写目录。D:\Apps\、桌面、U 盘都行。
     不要放 C:\Program Files（只读，写不了配置）。

  2. 双击 clash-verge.exe 即可。没有启动脚本，不需要。

     这个包改过两处源码：

     a) 启动时如果发现 exe 同级存在 data 目录，就把「应用数据目录」
        整个指向 data\。订阅、规则、日志、备份、单实例锁全部落在 data\ 里。
        不需要目录联接、不写 %APPDATA%，整个文件夹拷走就能用。

     b) 启动时如果发现 exe 同级存在 webview2\，会带上
        WEBVIEW2_BROWSER_EXECUTABLE_FOLDER 重新拉起自己一次（父进程立即退出），
        让 WebView2 加载器改用这份运行时。没有装 WebView2 的机器也能直接双击运行。

     两处都是「有就用、没有就回退官方行为」，删掉 data\ 或 webview2\
     就退化成官方版行为。

  3. TUN 模式：右键 exe →「以管理员身份运行」。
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
  部署方式）。它不被安装、不写注册表，程序启动时自动改用这份运行时，
  不需要任何环境变量或脚本。

  实现方式是程序检测到 webview2\ 后，带着环境变量重启自己一次
  （<100ms，任务栏里看不出变化）。这是必需的：WebView2 加载器在进程启动
  的最早期就把环境变量读走了，进程内再设已经来不及。

  想确认是否真的在用内置运行时：
    启动后执行
      Get-Process msedgewebview2 | Select-Object -ExpandProperty Path
    路径指向本目录下的 webview2\ 就说明生效了。

  内置版是 133.0.3065.92，已裁掉多余语言包、DRM 和 PDF 组件（557MB→410MB），
  只保留 en-US / en-GB / zh-CN / zh-TW。

  不想要这 410MB 的话，直接删掉 webview2\ 目录，
  程序会改用系统 WebView2，功能完全一样（但目标机必须已装 WebView2）。


五、已知问题

  - 本包只带稳定版内核 verge-mihomo。界面里切到 Alpha 内核会报错。
  - 不能和官方安装版同时运行，单实例锁 / 系统代理会互相打架。
  - 系统代理开着时强杀进程，代理可能残留，表现为上不了网。
    恢复：设置 → 网络和 Internet → 代理 → 关掉手动代理。
  - TUN 异常退出可能残留路由，表现同样是断网。
    恢复：重新开一次 TUN 再正常关掉。
  - WebView2 的缓存（EBWebView）仍然写在
    %LOCALAPPDATA%\io.github.clash-verge-rev.clash-verge-rev\ 下，
    几十 MB，纯缓存，删了无副作用。这个路径由 Tauri 内部固定，无法重定向。
  - 系统要求：Win10 1803+ / Win11，x64。


六、跟版

  新版本出来后重新跑一次 GitHub Actions，或用 7-Zip 解官方 setup，
  把 clash-verge.exe、verge-mihomo.exe、resources\ 覆盖进本目录。
  data\ 和 webview2\ 不要动。
