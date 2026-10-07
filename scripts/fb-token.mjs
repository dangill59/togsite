#!/usr/bin/env node
/**
 * Mint a long-lived Facebook Page access token.
 *
 * The short-lived user token the Graph API Explorer hands you lasts an hour or
 * two. What the site needs is a PAGE token derived from a LONG-LIVED user
 * token — that is the one that survives. The Aug 26 outage happened because a
 * 60-day token was installed once and never rotated.
 *
 * Everything stays on this machine: secrets are read from .env.fb and the
 * resulting token is written to .fb-page-token.txt (both gitignored). Nothing
 * secret is printed to the terminal — only masked previews.
 *
 * Setup — create .env.fb in the project root:
 *     FB_APP_ID=...
 *     FB_APP_SECRET=...
 *     FB_USER_TOKEN=...        # the short-lived token from the Explorer
 *
 * Then: node scripts/fb-token.mjs
 */
import { readFileSync, writeFileSync, existsSync } from 'node:fs';

const GRAPH = 'https://graph.facebook.com/v21.0';
const ENV_FILE = '.env.fb';
const OUT_FILE = '.fb-page-token.txt';

const mask = (t) => (t && t.length > 14 ? `${t.slice(0, 8)}…${t.slice(-4)} (${t.length} chars)` : '(short/empty)');

function readEnvFile(path) {
  if (!existsSync(path)) {
    console.error(`Missing ${path}. Create it with:\n\n  FB_APP_ID=...\n  FB_APP_SECRET=...\n  FB_USER_TOKEN=...\n`);
    process.exit(1);
  }
  const out = {};
  for (const line of readFileSync(path, 'utf8').split(/\r?\n/)) {
    const m = line.match(/^\s*([A-Z_]+)\s*=\s*(.*)\s*$/);
    if (m) out[m[1]] = m[2].replace(/^["']|["']$/g, '').trim();
  }
  return out;
}

async function graph(path, params) {
  const url = new URL(`${GRAPH}/${path}`);
  for (const [k, v] of Object.entries(params)) url.searchParams.set(k, v);
  const res = await fetch(url);
  const json = await res.json();
  if (json.error) throw new Error(`${json.error.message} (code ${json.error.code})`);
  return json;
}

const env = readEnvFile(ENV_FILE);
for (const k of ['FB_APP_ID', 'FB_APP_SECRET', 'FB_USER_TOKEN']) {
  if (!env[k]) { console.error(`${ENV_FILE} is missing ${k}`); process.exit(1); }
}

console.log('1. Exchanging the short-lived user token for a long-lived one…');
const longLived = await graph('oauth/access_token', {
  grant_type: 'fb_exchange_token',
  client_id: env.FB_APP_ID,
  client_secret: env.FB_APP_SECRET,
  fb_exchange_token: env.FB_USER_TOKEN,
});
console.log(`   got ${mask(longLived.access_token)}`);

console.log('2. Listing pages this user administers…');
const pages = await graph('me/accounts', { access_token: longLived.access_token });
if (!pages.data?.length) {
  console.error('   No pages returned. Is the account an admin of the band page, and was pages_show_list granted?');
  process.exit(1);
}

const appToken = `${env.FB_APP_ID}|${env.FB_APP_SECRET}`;
const lines = [];
for (const p of pages.data) {
  let expiry = 'unknown';
  try {
    const dbg = await graph('debug_token', { input_token: p.access_token, access_token: appToken });
    const e = dbg.data?.expires_at;
    expiry = e === 0 || e === undefined ? 'NEVER EXPIRES' : new Date(e * 1000).toISOString().slice(0, 10);
  } catch (err) {
    expiry = `debug_token failed: ${err.message}`;
  }
  console.log(`\n   Page:    ${p.name}`);
  console.log(`   ID:      ${p.id}`);
  console.log(`   Token:   ${mask(p.access_token)}`);
  console.log(`   Expires: ${expiry}`);
  lines.push(`# ${p.name}\nFB_PAGE_ID=${p.id}\nFB_PAGE_ACCESS_TOKEN=${p.access_token}\n`);
}

writeFileSync(OUT_FILE, lines.join('\n'), 'utf8');
console.log(`\n3. Wrote the full values to ${OUT_FILE} (gitignored).`);
console.log(`   Copy FB_PAGE_ACCESS_TOKEN and FB_PAGE_ID into Vercel, redeploy, then delete that file.`);
console.log(`   Also set FB_APP_ID and FB_APP_SECRET in Vercel so the weekly refresh cron can keep it alive.`);
