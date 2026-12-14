import rss from '@astrojs/rss';
import type { APIContext } from 'astro';
import { getCollection } from 'astro:content';

export async function GET(context: APIContext) {
  const articles = await getCollection('articles');
  return rss({
    title: '机场VPN（jichangvpn.vip）最新指南与档案更新',
    description: '2026-2027 机场推荐、VPN推荐、梯子指南、12家品牌档案与网络技术百科更新订阅。',
    site: context.site ?? 'https://jichangvpn.vip',
    items: articles.map((post) => ({
      title: post.data.title,
      pubDate: new Date(post.data.updatedAt),
      description: post.data.description,
      link: `/articles/${post.id}/`
    }))
  });
}
