import type { APIRoute } from 'astro';
import { getCollection } from 'astro:content';
import airports from '../../data/airports.json';

export const GET: APIRoute = async () => {
  const site = 'https://jichangvpn.vip';
  const lastmod = '2026-12-14';
  const articles = await getCollection('articles');

  const staticPaths = [
    '/',
    '/recommend/',
    '/vpn/',
    '/brands/',
    '/tools/',
    '/knowledge/',
    '/articles/',
    '/faq/',
    '/about/',
    '/editorial-policy/',
    '/review-methodology/',
    '/data-sources/',
    '/disclosure/',
    '/privacy/',
    '/terms/',
    '/disclaimer/',
    '/corrections/',
    '/changelog/',
    '/sitemap/'
  ];

  const brandPaths = airports.map((b) => `/brands/${b.slug}/`);
  const articlePaths = articles.map((a) => `/articles/${a.id}/`);
  const allPaths = [...staticPaths, ...brandPaths, ...articlePaths];

  const urlsXml = allPaths
    .map(
      (p) =>
        `  <url>\n    <loc>${site}${p}</loc>\n    <lastmod>${lastmod}</lastmod>\n    <changefreq>${p === '/' ? 'daily' : 'weekly'}</changefreq>\n    <priority>${p === '/' ? '1.0' : p.startsWith('/brands/') || p.startsWith('/articles/') ? '0.8' : '0.7'}</priority>\n  </url>`
    )
    .join('\n');

  const xml = `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urlsXml}\n</urlset>\n`;

  return new Response(xml, {
    headers: {
      'Content-Type': 'application/xml; charset=utf-8'
    }
  });
};
