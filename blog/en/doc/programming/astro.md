---
title: "We have moved! How a blog with no server publishes on time"
description: "Frikiteam left WordPress for a static site built with Astro. How scheduled posts, search and redirects were solved, and what failed on switch day."
updated: 2026-12-26
---

Four containers (PHP, MySQL, Redis and a TLS proxy), plus a script watching that nothing broke. All of that was needed to serve some 150 texts that changed, at most, once a day. Every visit ran code to generate a page identical to the previous one.

Since 22 November 2026, frikiteam.es has been a static site built with [Astro](https://astro.build) 7 and served from Cloudflare Workers. The old addresses still work, the RSS is still at `/feed/` and there are no cookies. What had to be solved were three things that seem to call for a server.

## Publishing at 9:00 with nobody to publish

The date is a piece of data on each article and a single filter decides what exists:

```ts
// src/lib/site.ts
const BUILD_TIME = Date.now();
export async function allPosts() {
  return (await getCollection('posts', (p) => p.data.date.getTime() <= BUILD_TIME))
    .sort((a, b) => b.data.date.getTime() - a.data.date.getTime());
}
```

Routes, RSS and sitemap all read from there, so a future post can't slip in anywhere. At the end of the build, another script reviews the generated files and stops it if it finds a scheduled post that got published or a due one that is missing.

Someone still has to build every morning. A GitHub Action does it by calling Cloudflare's *deploy hook*, at four different times:

```yaml
on:
  schedule:
    - cron: '5 7 * * *'    # 09:05 Madrid in summer
    - cron: '5 8 * * *'    # 09:05 Madrid in winter
    - cron: '35 9 * * *'   # catch-up
    - cron: '5 12 * * *'
```

Four, because GitHub's cron is not a clock. Its documentation [warns that it can be delayed and may even drop jobs](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows) under load. It happened to us: on 22/11/2026 neither the 07:05 nor the 08:05 UTC run executed, and the 09:00 post returned 404 until the Action was launched by hand. The first cron triggers arrived at 15:13, 16:11 and 19:29 UTC.

That is why every run first checks whether the post is already online and, if it is, does nothing. Repeating can't hurt.

## Searching without a database

[Pagefind](https://pagefind.app) indexes the already built HTML, right after `astro build`, and the browser only downloads the chunks of the index it needs. The search box doesn't even load with the page: it is requested when you open it, with `/` or `Ctrl/⌘+K`.

Measured with Chromium and no cache, a single pass per page, so take it as an order of magnitude: a post transferred 170 KB, and opening the search added about 50.

## Redirects without server rules

Cloudflare reads a `_redirects` file. Astro does not route files starting with `_`, so it is generated as `redirects.txt` and renamed when the build finishes. From it come the rules that keep the WordPress addresses alive.

There is a trap. `/devsecops/` redirected and `/devsecops`, without the slash, returned 404: the rule only matches the exact path. Now each one is emitted in both variants.

The other file that matters is the shortest one:

```jsonc
{
  "name": "frikiteam-astro",
  "compatibility_date": "2026-11-01",
  "assets": { "directory": "./dist", "not_found_handling": "404-page" }
}
```

Don't delete that `wrangler.jsonc`. Without it, `npx wrangler deploy` tries to configure the project by itself and adds the Cloudflare adapter, which breaks a purely static site. It was the first failure of the deployment.

These snippets are the ones from this blog in November 2026, trimmed. Versions will have moved since, so use them as a blueprint and not as a template to copy.

## Switch day

The switch was done in four phases, each with its check and its way back: final backup of WordPress, deployment of the new site, domain change and shutdown of the old one, without deleting it. One script repeated some 45 checks before and after.

If you are going to do something similar, watch the cache. WordPress was being served cached for a year at Cloudflare's edge; changing the origin without purging it and without removing the plugin's rules would have kept delivering the old pages. And stopping the containers wasn't enough: they had `restart: always` and would have come back after the next reboot.

There were two stumbles, and the automated check found them. For a few minutes the site was served with `noindex`, because the switch was on another branch that had not been deployed, and `www` spent a few hours without a DNS record. A site that loads tells you little: check indexing and redirects too.

## Where to go next

The post schema, the Markdown plugin, the headers, the SEO and the error table are on the [full documentation page](https://docs.frikiteam.es/en/doc/programming/astro/). Typos and questions go through [GitHub](https://github.com/rasty94/Frikiteam-docs/issues/new/choose).
