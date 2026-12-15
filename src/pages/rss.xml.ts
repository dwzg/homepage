import rss from '@astrojs/rss';
import type { APIContext } from 'astro';

import { SITE_DESCRIPTION, SITE_TITLE } from '../consts';
import { getPapers, getPosts } from '../lib/posts';

export async function GET(context: APIContext) {
  const posts = await getPosts();
  const papers = await getPapers();
  const items = [
    ...posts.map((post) => ({
      title: post.data.title,
      description: post.data.summary,
      pubDate: post.data.date,
      link: `/posts/${post.id}/`,
      categories: [post.data.project],
    })),
    ...papers.map((paper) => ({
      title: `Paper: ${paper.data.title}`,
      description: paper.data.summary,
      pubDate: paper.data.date,
      link: `/research/${paper.id}/`,
      categories: [paper.data.project],
    })),
  ].sort((a, b) => b.pubDate.getTime() - a.pubDate.getTime());
  return rss({
    title: SITE_TITLE,
    description: SITE_DESCRIPTION,
    site: context.site!,
    items,
  });
}
