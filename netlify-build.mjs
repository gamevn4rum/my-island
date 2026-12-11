/**
 * netlify-build.mjs
 *
 * Tiny "build" step for the static site: copies just the runtime files
 * (HTML / CSS / JS / referenced PNG + OGG assets) into `dist/` so that
 * Netlify ships a clean publish directory and not the 4 MB of design
 * reference PNGs, the prompt notes, the local .DS_Store entries, the
 * tooling scripts, and the editor's .webp duplicates that nothing on
 * the page actually loads.
 *
 * No external dependencies — runs on Node ≥ 16's built-in `fs.cpSync`.
 */

import {
    rmSync, mkdirSync, cpSync, existsSync, statSync, readdirSync, readFileSync, writeFileSync,
} from 'node:fs';
import { join, relative, sep } from 'node:path';

const ROOT = process.cwd();
const DIST = join(ROOT, 'dist');

// Audio clips actually fetched at runtime by src/ui/Audio.js. Anything
// else at root (including the orphaned `placement.ogg`) is skipped.
const AUDIO_FILES = [
    'menu_select_lightbulb.ogg',
    'new-placement.ogg',
    'waterPlacement.ogg',
    'brick-stone.ogg',
    'fence-woodenDecorations.ogg',
    'small-vegetations.ogg',
    'large-vegetations.ogg',
];

const ENTRIES = [
    'index.html',
    'styles.css',
    'src',
    'assets',
    ...AUDIO_FILES,
];

console.log('Building dist/ …');

rmSync(DIST, { recursive: true, force: true });
mkdirSync(DIST, { recursive: true });

let skipped = 0;
for (const entry of ENTRIES) {
    const src = join(ROOT, entry);
    if (!existsSync(src)) {
        console.warn(`  ! skipped (missing): ${entry}`);
        skipped++;
        continue;
    }
    const dst = join(DIST, entry);
    cpSync(src, dst, {
        recursive: true,
        // Filter out OS junk, the unused .webp duplicates living next to the
        // .png assets, and the source-only PNG dirs (`assets/raw/`,
        // `assets/raw_pending/`) — the runtime only ever fetches the trimmed
        // assets in `assets/` (+ `assets/newAsset/`), never the originals.
        filter: (s) => {
            const norm = s.replace(/\\/g, '/');
            const name = norm.split('/').pop();
            if (name === '.DS_Store') return false;
            if (name.endsWith('.webp')) return false;
            // Ignoring a directory skips its whole subtree (Node cpSync).
            if (/\/assets\/(raw|raw_pending)(\/|$)/.test(norm)) return false;
            return true;
        },
    });
    // Report the copied size (dst), not the source — the source `assets/`
    // dir still holds the 60 MB of `raw/` originals we deliberately skip.
    const sz = sizeOf(dst);
    console.log(`  ✓ ${entry.padEnd(34)} ${formatBytes(sz)}`);
}

injectPreloads();

const total = sizeOf(DIST);
console.log(`Built dist/ — ${formatBytes(total)} ready to publish.`);
if (skipped) process.exitCode = 1;

/**
 * First-visit latency: with no bundler, the browser only discovers each ES
 * module after parsing the one that imports it — one network round trip per
 * import level before any game code runs. Inject a `modulepreload` for every
 * module so they all download in parallel with the HTML.
 *
 * Generated from the files on disk, so new modules need no manual upkeep.
 * (Preloading the starter PNGs too was measured and rejected: under a
 * Fast-4G profile they slowed time-to-interactive by ~1.3 s by competing with
 * the modules; the loader's own parallel fetch queue does better.)
 */
function injectPreloads() {
    const htmlPath = join(DIST, 'index.html');
    const html = readFileSync(htmlPath, 'utf8');

    const modules = listFiles(join(DIST, 'src'))
        .filter(f => f.endsWith('.js'))
        .map(f => relative(DIST, f).split(sep).join('/'))
        .sort();

    const tags = modules.map(m => `    <link rel="modulepreload" href="${m}" />`).join('\n');
    writeFileSync(htmlPath, html.replace('</head>', `    <!-- injected by netlify-build.mjs -->\n${tags}\n</head>`));
    console.log(`  ✓ modulepreload: ${modules.length} modules`);
}

function listFiles(dir) {
    const out = [];
    for (const name of readdirSync(dir)) {
        const p = join(dir, name);
        if (statSync(p).isDirectory()) out.push(...listFiles(p));
        else out.push(p);
    }
    return out;
}

function sizeOf(p) {
    const st = statSync(p);
    if (st.isFile()) return st.size;
    let total = 0;
    for (const child of readdirSync(p)) {
        total += sizeOf(join(p, child));
    }
    return total;
}

function formatBytes(n) {
    if (n < 1024) return `${n} B`;
    if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`;
    return `${(n / (1024 * 1024)).toFixed(1)} MB`;
}
