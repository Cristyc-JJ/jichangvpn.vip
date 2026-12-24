import fs from 'node:fs';
import path from 'node:path';

const HOST = 'jichangvpn.vip';
const KEY = 'ef64c7087942452d98c1b0ccf60a401f';
const KEY_LOCATION = `https://${HOST}/${KEY}.txt`;
const ENDPOINT = 'https://api.indexnow.org/indexnow';

const sitemapPath = path.resolve('dist/sitemap.xml');
if (!fs.existsSync(sitemapPath)) {
  console.error('dist/sitemap.xml not found. Run npm run build first.');
  process.exit(1);
}

const xml = fs.readFileSync(sitemapPath, 'utf-8');
const urlList = [...new Set([...xml.matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => m[1].trim()))];

if (urlList.length === 0) {
  console.error('No URLs found in dist/sitemap.xml.');
  process.exit(1);
}

const payload = {
  host: HOST,
  key: KEY,
  keyLocation: KEY_LOCATION,
  urlList
};

console.log(`Submitting ${urlList.length} URLs to IndexNow (${ENDPOINT})...`);
const res = await fetch(ENDPOINT, {
  method: 'POST',
  headers: { 'Content-Type': 'application/json; charset=utf-8' },
  body: JSON.stringify(payload)
});

const text = await res.text();
console.log(`HTTP ${res.status} ${res.statusText}`);
if (text) console.log(text);

if (res.status !== 200 && res.status !== 202) {
  process.exit(1);
}
