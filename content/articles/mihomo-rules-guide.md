---
title: "Mihomo（Clash.Meta）规则配置指南：GeoSite、GeoIP 与高阶分流策略"
description: "深入解析 Mihomo 内核的规则匹配顺序、RULE-SET 远程规则集写法、Fake-IP 与 Redir-Host 机制差异及自定义分流排错。"
category: "客户端教程"
primaryKeyword: "Mihomo"
updatedAt: "2026-12-14"
isHowTo: true
sources:
  - "Mihomo（Clash.Meta）官方 Wiki 文档"
related:
  - label: "Clash Verge Rev 教程"
    href: "/articles/clash-verge-rev-guide/"
  - label: "DNS 异常排查"
    href: "/articles/dns-troubleshooting/"
  - label: "TUN 模式与系统代理"
    href: "/articles/tun-vs-system-proxy/"
---

无论是桌面端广受欢迎的 Clash Verge Rev、跨平台的新锐客户端 FlClash，还是 Android 端的诸多现代 Clash 衍生工具，它们底层的流量调度大脑都是开源的 Mihomo（原 Clash.Meta）内核。对于大多数普通用户而言，导入机场服务商下发的现成订阅配置文件即可直接上网；但在面对企业内网域名误走代理、特定海外工具无法访问、国内网站加载变慢或 DNS 泄漏等实际问题时，仅仅切换节点往往无济于事。

深入理解 Mihomo 内核的规则匹配引擎、域名前置嗅探以及 DNS 协同逻辑，能够帮您彻底摆脱对第三方现成配置的盲从，真正掌握网络流量的精细化路由控制权。

## 一、核心原理：自上而下的首次命中原则与 DNS 协同

要写出准确且高效的 Mihomo 分流配置，必须先吃透其底层数据包流转的两个核心机制。

### 1. 自上而下的首次命中原则（First Match Wins）

当 Mihomo 运行在「规则（Rule）」模式下时，每一个进入内核的网络连接请求（无论是来自浏览器的域名访问，还是来自终端的直接 IP 连接）都会严格按照配置文件中 `rules:` 列表的先后顺序，**自上而下依次进行特征比对**。

只要请求的域名、目标 IP、端口或进程名称命中了某一行规则，Mihomo 就会**立即停止继续向下扫描**，并立刻将这条连接交由该规则指定的目标策略组（例如 `DIRECT` 直连、`REJECT` 拒绝或 `Proxy` 代理组）处理。如果内核一路扫描到规则列表的最末尾，依然没有任何一行规则与之匹配，流量就会最终落入最后一行兜底规则（通常写为 `MATCH,Proxy`）。

正是由于这一机制，**规则的排列顺序决定了最终的路由生死**。举个最常见的错误例子：如果您把一条涵盖范围极广的 `GEOSITE,cn,DIRECT` 放在了规则列表最顶部，而把某条针对特定国内域名走代理的规则放到了底部，那么请求在顶部就已经被 `DIRECT` 规则截胡并放行，底部的那条定制规则永远没有机会被执行。

### 2. Fake-IP 与 Redir-Host 双模式 DNS 架构

在传统代理模式中，本机应用总是先请求真实 DNS 解析出目标 IP，再拿着 IP 去对比规则，这不仅容易遭到本地运营商 DNS 污染，还会白白浪费一次往返延迟。Mihomo 在 `dns:` 配置块中提供了两种核心工作模式：

- **Fake-IP 模式（现代推荐）**：当本地程序发起域名查询时，Mihomo 不会等待远程服务器返回真实 IP，而是立即从内存池中分配一个保留段的虚拟 IP（默认为 `198.18.0.1/16`）返回给应用程序，并在内存中将这个虚拟 IP 与真实域名绑定。应用程序拿到虚拟 IP 后立刻发起连接，Mihomo 再还原出真实域名去匹配规则；如果命中直连，内核才去向国内 DNS 解析真实 IP 并直连；如果命中代理，内核甚至无需在本地解析，直接将域名发给远端代理节点去解析。这种方式彻底消除了本地 DNS 泄漏风险，且首包响应极快。
- **Redir-Host 模式**：内核会真实向配置的上游 DNS 服务器请求目标域名对应的真实 IP，拿到结果后再返回给应用并顺带进行 `GEOIP` 等 IP 级规则匹配。这种模式仅在极少数特殊场景（例如某些必须拿到真实远程 IP 才能正常校验的内网软件）下才考虑使用，日常响应速度与抗污染能力均不如 Fake-IP。

### 3. 双阶段分流：域名阶段与 IP 阶段

Mihomo 在处理一个请求时，实际上经历了“先看域名、再看 IP”的双阶段逻辑。当浏览器发起基于域名的连接时，内核先用 `DOMAIN`、`DOMAIN-SUFFIX`、`DOMAIN-KEYWORD` 和 `GEOSITE` 这些域名型规则进行匹配。只有当所有前置域名规则都没有命中，且后续遇到了未加 `no-resolve` 的 `IP-CIDR` 或 `GEOIP` 规则时，内核才会触发真实的 DNS 解析拿到目标 IP，进入 IP 阶段进行归属地比对。因此，把高频域名规则尽量排在 `GEOIP` 之前，是保持 Mihomo 低延迟运行的核心秘诀。

## 二、准备条件与核心规则语法对照

在动手编写或修改覆写规则前，建议先准备好调试环境：在您的客户端（如 Clash Verge Rev）中开启「连接（Connections）」实时监控面板，并熟悉下表所列的 Mihomo 八类核心匹配指令：

| 规则关键字 | 匹配目标对象 | 典型配置写法示例 | 核心原理与注意事项 |
| --- | --- | --- | --- |
| DOMAIN | 完整精确域名 | `DOMAIN,api.example.com,Proxy` | 仅匹配完全一致的域名，不含子域名 |
| DOMAIN-SUFFIX | 主域名及所有子域名 | `DOMAIN-SUFFIX,jichangvpn.vip,DIRECT` | 最常用指令，涵盖主域及各级子域且开销极低 |
| DOMAIN-KEYWORD | 域名中包含的任意关键词 | `DOMAIN-KEYWORD,google,Proxy` | 匹配范围较宽，需谨防误伤包含相同字母的国内域名 |
| IP-CIDR | 目标 IPv4 地址段 | `IP-CIDR,192.168.0.0/16,DIRECT,no-resolve` | 面对域名请求时，附加 `no-resolve` 可跳过冗余本地 DNS 查询 |
| IP-CIDR6 | 目标 IPv6 地址段 | `IP-CIDR6,fc00::/7,DIRECT,no-resolve` | 匹配局域网及特定 IPv6 地址段 |
| GEOSITE | 内置或远程域名数据库 | `GEOSITE,cn,DIRECT` | 依赖 `geosite.dat` 文件，一站式覆盖数万常用域名 |
| GEOIP | 目标 IP 归属国家或地区 | `GEOIP,CN,DIRECT` | 依赖 `geoip.dat` 文件，通常置于末尾作为 IP 级兜底 |
| PROCESS-NAME | 发起连接的本地进程名 | `PROCESS-NAME,curl.exe,Proxy` | 仅桌面端有效，适合针对特定软件强制定向 |

## 三、分步操作：通过订阅覆写安全定制规则

在实际运维中，切忌直接用记事本打开客户端目录里的原始订阅文件进行修改——因为只要机场订阅触发自动更新，您所有的心血都会被新文件覆盖。正确的做法是利用客户端提供的扩展覆写（Merge / Override）功能。

### 第一步：确定规则插入位置

1. 打开 Clash Verge Rev 的「订阅（Profiles）」页面，右键点击当前正在使用的配置卡片，选择「编辑扩展覆写（Merge）」。
2. 明确优先级需求：如果您希望某个域名**绝对优先**命中（例如覆盖机场原有的错误分流），请使用 `prepend-rules` 字段，它会将您的规则强行插入到原规则列表的**最顶部**；如果仅需在最后兜底前补充少量次级规则，则谨慎使用插入逻辑（注意千万不要插在 `MATCH` 之后）。

### 第二步：挂载远程规则集（RULE-SET）

当个人需要维护数百条特定服务域名时，逐行手写 `DOMAIN-SUFFIX` 会非常臃肿。Mihomo 支持通过 `rule-providers` 挂载外部远程规则集，并在 `rules` 中用 `RULE-SET` 调用：

- `behavior: domain`：专用于纯域名列表，内核会构建树状索引，匹配速度极快，适合上万行级别的大型域名集。
- `behavior: ipcidr`：专用于纯 IP 段列表，搭配 `no-resolve` 参数使用效果最佳。
- `behavior: classical`：传统混合格式，支持在同一个文件内混写域名、关键词与 IP 段规则，灵活性高但内存占用略高于前两者。

### 第三步：开启域名嗅探（Sniffer）

部分客户端或桌面应用在发起连接前已经自行通过本地缓存拿到了目标 IP，导致它们向 Mihomo 发起的是纯 IP 请求而非域名请求。如果不加处理，纯 IP 请求就会跳过所有前置的 `DOMAIN` 与 `GEOSITE` 规则，直接落入末尾的 `GEOIP` 或 `MATCH`。在配置中启用 `sniffer` 后，Mihomo 会主动嗅探 TLS 握手包中的 SNI 字段与 HTTP 请求头中的 Host 字段，将真实域名重新提取出来进行精准分流。

### 第四步：理解内建 `GEOSITE` 的组合标签与排除语法

Mihomo 内置的 `geosite.dat` 数据库（通常来源于社区维护的 V2Ray 域名列表项目）不仅包含单一国家或公司标签，还支持丰富的组合属性查询，非常实用：

- `GEOSITE,cn`：收录了绝大多数中国大陆常用互联网服务、国内高校、政府机构与主流国内云厂商域名。
- `GEOSITE,geolocation-!cn`：专门收录明确位于海外的常见服务域名，将其放在 `GEOSITE,cn` 之前或配合 `Proxy` 策略组使用，能让绝大多数海外网站在域名阶段就直接命中代理，完全不必等到末尾再去查 `GEOIP`。
- `GEOSITE,category-ads-all`：常见广告追踪与遥测域名集合，配合 `REJECT` 策略可实现轻量级的全系统域名前置屏蔽（注意部分国内软件的开屏或统计接口屏蔽后可能影响正常加载，需按需取舍）。
- 属性过滤语法（如 `@cn`）：部分海外跨国企业在境内设有独立 CDN 或合规服务域名，通过在标签后附加 `@cn`（例如 `GEOSITE,apple@cn,DIRECT`），可以精准放行苹果等公司的国内 CDN 加速域名，既能直连满速下载系统更新，又不影响其海外账号服务走代理。

## 四、配置示例：完整实用的 Mihomo 规则与 DNS 协同模板

以下是一份经过生产环境验证的 Mihomo 覆写模板片段。它涵盖了局域网直连、精准 DNS 分流、域名嗅探以及远程规则集挂载，您可以根据实际策略组名称（此处假设代理组名为 `Proxy`）微调后直接放入扩展覆写中使用：

```yaml
# 1. 域名嗅探配置，防止纯 IP 请求绕过域名规则
sniffer:
  enable: true
  parse-pure-ip: true
  sniff:
    TLS:
      ports: [443, 8443]
    HTTP:
      ports: [80, 8080-8880]
      override-destination: true

# 2. DNS 协同与防泄漏配置
dns:
  enable: true
  ipv6: false
  enhanced-mode: fake-ip
  fake-ip-range: 198.18.0.1/16
  fake-ip-filter:
    - "*.lan"
    - "*.local"
    - "localhost.ptlogin2.qq.com"
    - "+.stun.*.*"
    - "time.*.com"
    - "ntp.*.com"
  default-nameserver:
    - 223.5.5.5
    - 119.29.29.29
  nameserver:
    - https://dns.alidns.com/dns-query
    - https://doh.pub/dns-query
  nameserver-policy:
    "geosite:cn,private":
      - https://dns.alidns.com/dns-query
      - https://doh.pub/dns-query
    "geosite:geolocation-!cn":
      - https://dns.google/dns-query
      - https://cloudflare-dns.com/dns-query

# 3. 挂载远程规则集示例
rule-providers:
  custom_direct:
    type: http
    behavior: domain
    url: "https://example.com/rules/direct-domains.yaml"
    path: ./ruleset/custom_direct.yaml
    interval: 86400

# 4. 前置高优先级规则列表
prepend-rules:
  # 私有局域网段强制直连，严禁触发 DNS 远程解析
  - IP-CIDR,127.0.0.0/8,DIRECT,no-resolve
  - IP-CIDR,10.0.0.0/8,DIRECT,no-resolve
  - IP-CIDR,172.16.0.0/12,DIRECT,no-resolve
  - IP-CIDR,192.168.0.0/16,DIRECT,no-resolve

  # 引用上方定义的远程规则集
  - RULE-SET,custom_direct,DIRECT

  # 高频开发与内网直连域名
  - DOMAIN-SUFFIX,tsinghua.edu.cn,DIRECT
  - DOMAIN-SUFFIX,aliyun.com,DIRECT

  # 强制指定走代理的海外工具域名
  - DOMAIN-SUFFIX,github.com,Proxy
  - DOMAIN-SUFFIX,anthropic.com,Proxy
```

### 4. 如何结合 `PROCESS-NAME` 与 `DST-PORT` 做高级分流

除了按域名和 IP 划分，Mihomo 还支持基于本地进程名和目标端口号的规则指令。例如，在桌面端如果您希望所有发往远程数据库端口或邮件客户端标准端口的流量强制直连公司节点，可以组合使用 `DST-PORT,25,DIRECT` 或 `PROCESS-NAME,Thunderbird.exe,DIRECT`；而在调试跨区开发工具时，针对特定 CLI 程序单独指定策略组也非常方便。需注意的是，当多个条件需要同时满足时，Mihomo 同样支持逻辑组合规则（`AND`、`OR`、`NOT`），例如 `AND,((DOMAIN-SUFFIX,example.com),(DST-PORT,443)),Proxy`，能够实现极高精度的条件路由。

### 4. 利用 Mihomo 的 `fallback` DNS 分组提升海外解析抗干扰能力

在部分运营商网络环境下，仅配置单个海外 DoH 服务器有时会遇到偶发抖动。在 Mihomo 的 `dns:` 模块中，除了 `nameserver` 与 `nameserver-policy` 外，还可以配合 `fallback` 与 `fallback-filter` 使用：当主 DNS 解析返回的结果被判定为境外 IP 时，内核会自动采用更纯净的 `fallback` 加密 DNS（如 `tls://8.8.4.4:853` 或 `https://1.1.1.1/dns-query`）结果，从而在保证国内域名极速解析的同时，进一步加固海外域名防污染能力。

## 五、验证方法：如何确认规则与 DNS 按预期生效

修改配置并点击重载后，切忌凭感觉判断结果，建议利用以下三个维度进行严谨核验：

1. **连接日志精准审计**：打开客户端的「连接（Connections）」监控面板，清空历史列表后在浏览器中访问您刚刚添加规则的目标网站（例如 `github.com`）。在连接列表顶部过滤框输入 `github`，仔细核对记录行的「Rule（命中规则）」列和「Chains（链路出口）」列。如果显示命中了 `DOMAIN-SUFFIX,github.com` 且链路指向您的节点名，说明自定义规则已成功置顶并生效。
2. **Fake-IP 工作状态核验**：打开电脑终端执行 `nslookup www.google.com` 或 `ping www.google.com`。如果返回的解析 IP 地址落在了 `198.18.x.x` 网段，说明 Mihomo 的 Fake-IP 虚拟地址池正在正常拦截并映射查询请求；同时测试 `nslookup www.baidu.com`，若经过 `fake-ip-filter` 或直连处理并返回了真实的国内服务器 IP，说明国内外 DNS 分流边界清晰。
3. **DNS 泄漏排查**：访问常用的在线 DNS 泄漏测试网页，观察检测结果列表中出现的 DNS 服务器归属地。在健康的配置下，列表中应当只出现海外公共 DNS（如 Cloudflare、Google）或您落地节点所在地区的解析服务器，绝不应出现您本地宽带运营商（如本地电信、联通）的 DNS 地址。

## 六、常见故障排查

在自行维护 Mihomo 规则的过程中，以下四类报错与异常最为常见，可对照快速修复：

### 1. 明明加了自定义规则，流量却依然走错出口

九成以上是因为规则位置或匹配优先级问题。请检查两点：第一，您是否误将规则写在了 `append-rules` 中导致它排在了 `MATCH` 兜底行之后；第二，检查原配置上方是否已经存在范围更宽泛的 `DOMAIN-KEYWORD` 或 `GEOSITE` 规则提前截胡了该请求。务必使用 `prepend-rules` 将高优先级规则置于最顶部，并重载配置后再在 Connections 面板验证。

### 2. `GEOIP,CN` 命中频繁且网页打开明显卡顿

这通常是因为配置文件把 `GEOIP,CN,DIRECT` 放得过于靠前，且前面缺少足够覆盖率的 `GEOSITE` 域名前置分流。由于 `GEOIP` 需要先拿到目标的真实 IP 才能查表判断归属国，当大量海外域名在到达 `GEOIP` 之前未能被域名规则拦截时，内核会被迫先向本地 DNS 发起大量同步查询，导致页面首屏加载卡顿。解决方案是在 `GEOIP,CN,DIRECT` 之前先放置 `GEOSITE,geolocation-!cn,Proxy` 与 `GEOSITE,cn,DIRECT`，让 95% 以上的请求在域名阶段就直接完成分流，无需触发 IP 查询。

### 3. 启动时提示远程 `RULE-SET` 下载超时

如果您在 `rule-providers` 中引用了托管在 GitHub Raw 等海外地址的第三方规则集，而此时电脑尚未连上可用代理节点，Mihomo 在初始化阶段拉取这些文件时就会直接超时报错，甚至导致内核启动失败。建议尽量优先使用客户端内置的 `GEOSITE` 和 `GEOIP` 离线数据库；若确需使用外部规则集，请为其链接配置国内可直连的镜像加速源，或通过客户端「通过代理更新」机制完成首次本地缓存。

### 4. 开启 Fake-IP 后部分内网系统或企业 VPN 无法连接

某些企业专用的远程接入软件、网络时间同步协议或局域网投屏工具，无法识别 `198.18.x.x` 这类虚拟 IP 地址，拿到 Fake-IP 后会直接报错断开。遇到此类兼容性问题，只需通过抓包或连接日志找到该软件请求的域名，将其添加到 `dns.fake-ip-filter` 白名单列表中（如 `"+.corp-vpn.com"`），让这些特定域名直接获取真实 IP 即可恢复正常。

## 七、常见问题（FAQ）

### 4. 如何防止远程规则集更新把本地内存撑爆或拖慢启动？

在配置 `rule-providers` 时，建议为每个外部规则集合理设置 `interval` 自动更新周期（例如 `86400` 秒即每天一次，切勿设为几十秒高频拉取），并尽量选用 `behavior: domain` 或 `behavior: ipcidr` 格式，它们的二进制树索引比 `classical` 混合格式节省大量内存。此外，避免同时订阅功能高度重叠的多份全量规则集，保持总规则条数精简清晰。

### 日常使用中，Fake-IP 和 Redir-Host 到底应该选哪一个？

对于 99% 的桌面端与移动端日常用户，强烈推荐默认使用 `fake-ip` 模式。它不仅能大幅缩短网页打开的首次等待时间，还能从根本上杜绝本地运营商 DNS 污染与 DNS 泄漏问题。只有当您运行某些极其特殊的本地服务、且明确要求必须由操作系统拿到远端真实 IP 才能完成校验时，才建议临时切换为 `redir-host` 模式。

### 为什么 `IP-CIDR` 规则的末尾经常要加上 `no-resolve` 参数？

当浏览器向 Mihomo 发起一个基于域名的请求（例如访问 `example.com`）时，如果规则列表中间遇到了一条没有加 `no-resolve` 的 `IP-CIDR` 规则，Mihomo 为了判断这个域名解析出来的 IP 是否落在这个网段里，会被迫暂停匹配并去发起一次真实的 DNS 解析，这会造成严重的解析延迟甚至 DNS 泄漏。加上 `no-resolve` 后，内核遇到纯域名请求时会直接跳过该 IP 规则，只有当请求本身就是直接连向某个 IP 地址时才进行比对，既保证了安全又提升了匹配效率。

### 内置的 `GEOSITE` 和 `GEOIP` 数据库需要多久更新一次？

互联网域名与 IP 地址段处于持续动态变化中，建议每两周到一个月更新一次数据库即可。在 Clash Verge Rev 等现代客户端的设置页面中，通常都自带「更新 GeoData」的一键按钮，或者支持配置定时自动更新链接，无需每次手动下载替换。

### 如何使用 `PROCESS-NAME` 按软件进程名称进行精细分流？

在 Windows 或 macOS 桌面端，如果您希望某个特定软件（例如某个终端下载工具或特定网盘客户端）无论访问什么地址都强制直连或强制走代理，可以在 `prepend-rules` 中添加进程名规则，例如在 Windows 上写 `PROCESS-NAME,aria2c.exe,DIRECT`，在 macOS 上写 `PROCESS-NAME,curl,Proxy`。需要注意的是，该指令仅在桌面端且能正确识别进程上下文时生效，移动端由于系统沙盒限制通常无法精确获取所有第三方应用进程名。
