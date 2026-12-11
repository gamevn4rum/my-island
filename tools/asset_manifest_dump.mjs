/**
 * asset_manifest_dump.mjs — print every manifest entry's geometry as JSON
 * (neutral set + every theme), for tools/optimize_assets.py.
 *
 *   node tools/asset_manifest_dump.mjs > manifest.json
 *
 * Needs a Node that runs ES-module syntax in .js files without a
 * package.json (Node ≥ 22.12; older Nodes: add --experimental-detect-module).
 * Dev tool only — never shipped.
 */
import { ALL_ASSETS } from '../src/assets/assetManifest.js';

const seen = new Map();
for (const a of ALL_ASSETS) {
    if (!a.filename) continue;
    const row = {
        id: a.id,
        filename: a.filename,
        kind: a.kind,
        footprint: a.footprint,
        sizeScale: a.sizeScale ?? 1,
        tileLike: a.tileLike === true,
        fitCell: a.fitCell === true,
        flatBase: a.flatBase === true,
    };
    // Several ids can share one PNG; keep the one needing the most pixels.
    const prev = seen.get(a.filename);
    if (!prev || (row.footprint.w + row.footprint.d) * row.sizeScale >
                 (prev.footprint.w + prev.footprint.d) * prev.sizeScale) {
        seen.set(a.filename, row);
    }
}
process.stdout.write(JSON.stringify([...seen.values()], null, 2));
