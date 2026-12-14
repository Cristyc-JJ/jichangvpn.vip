import { defineCollection, z } from 'astro:content';
import { glob } from 'astro/loaders';

const articles = defineCollection({
  loader: glob({ pattern: '**/*.md', base: './content/articles' }),
  schema: z.object({
    title: z.string(),
    description: z.string(),
    category: z.enum(['机场选购', 'VPN与工具', '客户端教程', '网络技术与排障']),
    primaryKeyword: z.string(),
    updatedAt: z.string().default('2026-12-14'),
    isHowTo: z.boolean().default(false),
    sources: z.array(z.string()).default(['机场VPN编辑部整理']),
    related: z.array(z.object({ label: z.string(), href: z.string() })).default([])
  })
});

export const collections = { articles };
