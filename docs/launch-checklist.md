# 上线前验收清单（Launch Checklist）

1. `npm run check`（Astro 类型检查与 `tsc --noEmit` 零错误）
2. `npm run build`（静态构建 + Pagefind 全站索引生成）
3. `npm run audit`（全站内链、外链 CTA、12 家品牌数据完整性、图片/Logo 资源、Canonical、Meta、H1 唯一性、JSON-LD、Sitemap、Robots.txt、关键词去重检查）
4. 移动端与多视口测试（320px、360px、375px、390px、414px、430px、768px、1024px、1440px、1920px 无横向溢出与重叠）
5. 浏览器 Console 零报错、所有页面 HTTP 200 验证
6. 输出完整审计报告至 `/reports/` 目录
