# License and source notes / 许可与源码说明

The [WKE header](wke/wke.h) credits BlzFans and identifies the license as LGPL. Its notice does not specify a version. This repository contains multiple components with separate notices. This index does not change their terms.

[WKE 头文件](wke/wke.h) 标明原作者 BlzFans 和 LGPL 许可，未指定具体版本。仓库包含多种独立许可，以下索引用于查找原文，不改变其条款。

| Component / 组件 | Notices / 许可原文 |
| --- | --- |
| WebCore | [Apple](Source/WebCore/LICENSE-APPLE) · [LGPL 2](Source/WebCore/LICENSE-LGPL-2) · [LGPL 2.1](Source/WebCore/LICENSE-LGPL-2.1) |
| JavaScriptCore | [COPYING.LIB](Source/JavaScriptCore/COPYING.LIB) |
| dtoa | [COPYING](Source/JavaScriptCore/wtf/dtoa/COPYING) · [LICENSE](Source/JavaScriptCore/wtf/dtoa/LICENSE) |
| ICU | [JavaScriptCore](Source/JavaScriptCore/icu/LICENSE) · [WebCore](Source/WebCore/icu/LICENSE) |

For a binary distribution, inventory the actual linked dependencies, retain the applicable notices and check the corresponding source and relinking requirements. The [Win64 recipe](tools/win64/README.md) uses an external porting kit and dependency cache. Include their applicable terms in your review along with the Microsoft runtime terms.

分发二进制前，请清点实际链接的依赖，保留适用声明，并核对相应源码及重新链接要求。[Win64 构建](tools/win64/README.md) 使用外部移植工具和依赖缓存，审核时也要覆盖这些输入及微软运行库的分发条件。
