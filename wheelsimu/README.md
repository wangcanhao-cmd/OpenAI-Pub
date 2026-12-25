# 盘魔 WheelSimu · WebRTC 直连版（r13）

手机入口 https://wangcanhao-cmd.github.io/OpenAI-Pub/wheelsimu/?v=70221-r13

## 电脑

使用带 WebRTC 按钮的 WheelSimu Server 7.0.1.6（构建 972d6e94）。完整解压到独立目录，保留全部 DLL。需要可用的 vJoy 驱动、.NET Framework 4.7.2 或更高版本（net472 包）和 Microsoft Edge WebView2 Runtime。
WebView2 https://developer.microsoft.com/microsoft-edge/webview2/
如 Windows 提示，允许此应用在受信任的专用网络上通信。无需开放公网端口。
关闭旧服务端。启动 WheelSimu Server.exe，点击窗口底部 WebRTC · iPhone / Web。无需预先启动 TCP、UDP 或蓝牙。原来的三种模式仍可单独使用，切换前先停止当前模式。

## 一次配对

1. 电脑与手机连接同一局域网。复制电脑窗口的 WS1. 文本，通过可信的私人渠道发给自己的手机，勿公开。
2. 在 iPhone 上打开盘魔网页版，点 WebRTC 配对，粘贴完整电脑文本，点生成手机回复。
3. 将完整的 WS2. 回复发回自己的电脑，粘贴到同一个窗口，点完成配对。保留双方窗口，配对过程中不要刷新。
4. 看到已配对后，关闭手机配对框，点 PLAY，允许方向传感器和本地网络访问，保持手机立起，点连接。收到服务端回执后才开始发送实际操作。
5. 断开驾驶后可在同一通道重新连接。退出网页、关闭电脑配对窗口或系统回收页面后需重新配对。

## 工作方式与排查

配对文本包含本次会话的网络候选和凭据。只与自己的设备交换。应用不配置 STUN、TURN 或信令服务器。网络必须允许两台设备直接互通。访客 Wi-Fi、网络隔离、VPN、防火墙或浏览器隐藏局域网地址都可能阻止直连。配对失败时在两端解除并重新配对。若已配对但未收到回执，先检查 vJoy 驱动、设备占用及电脑日志。

WebRTC DataChannel 使用无序传输、零重传，控制包带会话号与递增序号。服务端过滤过期数据，停止、断线或 1.5 秒未收到有效控制数据时回中。界面中的反馈仅代表返回的数据，不保证 iOS 振动。首次使用请先在 vJoy 监视器中验证回中、踏板与按键。

此版本不需要 Node.js、Cloudflare 或旧的 WSS 桥接。旧的 bridge 目录仅供历史版本参考。
