/** 把 src/icons.ts 的图标内联成可直接光栅化的 HTML（供自检脚本使用）。 */
const fs = require('fs');
const src = fs.readFileSync(__dirname + '/../src/icons.ts', 'utf8');
const names = [...src.match(/export type IconName =\n([\s\S]*?);/)[1].matchAll(/'([a-z]+)'/g)].map((m) => m[1]);
const body = src.match(/const PATHS: Record<IconName, string> = \{([\s\S]*?)\n\};/)[1];
const icons = {};
for (const m of body.matchAll(/([a-z]+): `([\s\S]*?)`/g)) icons[m[1]] = m[2];

const ATTR = {
  'ic-line ic-line--bold': 'fill="none" stroke="#4f4c2e" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"',
  'ic-line ic-line--hair': 'fill="none" stroke="#8b8869" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"',
  'ic-line': 'fill="none" stroke="#4f4c2e" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"',
  'ic-fill ic-fill--ochre': 'fill="#d79a55" stroke="none"',
  'ic-fill ic-fill--mustard': 'fill="#f2cf83" stroke="none"',
  'ic-fill ic-fill--mint': 'fill="#8ad4bc" stroke="none"',
  'ic-fill ic-fill--cream': 'fill="#fdf8e9" stroke="none"',
  'ic-hatch ic-hatch--ochre': 'fill="none" stroke="#b0763c" stroke-linecap="round" opacity="0.62"',
  'ic-hatch ic-hatch--mustard': 'fill="none" stroke="#d79a55" stroke-linecap="round" opacity="0.62"',
  'ic-hatch ic-hatch--mint': 'fill="none" stroke="#5fae95" stroke-linecap="round" opacity="0.62"'
};
function inline(fragment) {
  let out = fragment;
  for (const key of ['ic-line ic-line--bold', 'ic-line ic-line--hair', 'ic-line', 'ic-fill ic-fill--ochre', 'ic-fill ic-fill--mustard', 'ic-fill ic-fill--mint', 'ic-fill ic-fill--cream']) {
    out = out.split('class="' + key + '"').join(ATTR[key]);
  }
  return out.replace(/class="ic-fill"/g, 'fill="none" stroke="none"');
}
const only = process.argv.slice(2);
const list = only.length ? only : names;
for (const n of list) if (!icons[n]) { console.error('no impl for icon:', n); process.exit(1); }
const html = '<html><body>' + list.map((n) => `<div data-cell="${n}"><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32" width="32" height="32">${inline(icons[n])}</svg></div>`).join('') + '</body></html>';
fs.writeFileSync('/tmp/icon_raw.html', html);
console.log('wrote /tmp/icon_raw.html with', list.length, 'icons');
